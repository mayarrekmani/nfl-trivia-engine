"""Dream Team: eight slots, one constraint, scored against the best lineup that was possible.

A player's value is a career regular-season total through the cutoff: PPR fantasy points for
offense, IDP points (docs/data-rules.md) for defense. A constraint limits who may be picked, not
which seasons count towards the value.
"""

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.engine import tuning as tune
from app.nfl import tiers
from app.nfl.data import FIRST_SEASON, info
from app.nfl.names import normalize, strip_suffix

THEMES: dict[str, list[str]] = json.loads(Path(__file__).with_name("themes.json").read_text())
OFFENSE, DEFENSE = ("QB", "RB", "WR", "TE"), ("DL", "LB", "DB")
# IDP points per tackle, sack, interception and forced fumble
IDP = {"def_tackles": 1, "def_sacks": 4, "def_interceptions": 5, "def_fumbles_forced": 3}
SLOTS: dict[str, tuple[str, ...]] = {
    "QB": ("QB",), "WR1": ("WR",), "WR2": ("WR",), "RB1": ("RB",), "RB2": ("RB",),
    "FLEX": ("RB", "WR", "TE"), "TE": ("TE",), "DEF": DEFENSE,
}  # fmt: skip
# the fewest eligible players a constraint may leave for each slot
MINIMUM = {"QB": 3, "WR1": 5, "WR2": 5, "RB1": 5, "RB2": 5, "FLEX": 12, "TE": 3, "DEF": 5}
KINDS = ("all_time", "team", "theme", "decade", "college")
# 1999 counts with the 2000s: it is the only season of the nineties in the data
DECADES = {"2000s": (1999, 2009), "2010s": (2010, 2019), "2020s": (2020, 2029)}
TRIES = 40


class NoValidConstraint(Exception):
    pass


@dataclass
class Candidate:
    player_id: str
    name: str
    group: str
    value: float
    last_season: int


def pool(db: Session, c: dict[str, Any], cutoff: int) -> dict[str, Candidate]:
    """Every player who may be picked under constraint `c`."""
    idp = " + ".join(f"{w} * COALESCE(SUM(s.{col}), 0)" for col, w in IDP.items())
    where, params = "", {"cutoff": cutoff, "off": list(OFFENSE), "def": list(DEFENSE)}
    history = (
        "AND EXISTS (SELECT 1 FROM player_team_history h WHERE h.player_id = p.player_id "
        "AND h.season <= :cutoff AND {})"
    )
    if c["type"] == "team":
        where = history.format("h.team_id = :team")
        params["team"] = c["value"]
    elif c["type"] == "decade":
        where = history.format("h.season BETWEEN :a AND :b")
        params["a"], params["b"] = DECADES[c["value"]]
    elif c["type"] == "college":
        where = (
            "AND EXISTS (SELECT 1 FROM player_bio b WHERE b.player_id = p.player_id "
            "AND :college = ANY(string_to_array(b.college, '; ')))"
        )
        params["college"] = c["value"]
    rows = db.execute(
        text(
            f"""SELECT p.player_id, p.display_name, p.position_group, p.last_season,
  CASE WHEN p.position_group = ANY(:off) THEN COALESCE(SUM(s.fantasy_points_ppr), 0)
       ELSE {idp} END AS value
FROM players p JOIN player_season_stats s ON s.player_id = p.player_id
WHERE s.season_type = 'REG' AND s.season <= :cutoff
  AND (p.position_group = ANY(:off) OR p.position_group = ANY(:def)) {where}
GROUP BY p.player_id"""
        ),
        params,
    )
    words = set(THEMES[c["value"]]) if c["type"] == "theme" else None
    return {
        r.player_id: Candidate(
            r.player_id, r.display_name, r.position_group, float(r.value), r.last_season
        )
        for r in rows
        if r.value > 0
        and (words is None or words & set(strip_suffix(normalize(r.display_name)).split()))
    }


def possible(players: dict[str, Candidate]) -> bool:
    return all(
        sum(p.group in SLOTS[slot] for p in players.values()) >= n for slot, n in MINIMUM.items()
    )


def well_known(
    players: dict[str, Candidate], famous: list[str] | None, slots: list[str], used: set[str]
) -> bool:
    """Every listed slot has several unused famous players (no pool: always true)."""
    if famous is None:
        return True
    known = set(famous) - used
    return all(
        sum(p.group in SLOTS[s] and p.player_id in known for p in players.values())
        >= tune.FAMOUS_SLOT["easy"]
        for s in slots
    )


def _values(db: Session, kind: str, cutoff: int) -> list[str]:
    if kind == "team":
        return list(db.scalars(text("SELECT team_id FROM teams")))
    if kind == "theme":
        return list(THEMES)
    if kind == "decade":
        return [d for d, (a, _) in DECADES.items() if a <= cutoff]
    if kind == "college":  # only well represented colleges can fill eight slots
        return list(
            db.scalars(
                text(
                    "SELECT college FROM (SELECT unnest(string_to_array(college, '; ')) AS college "
                    "FROM player_bio WHERE rookie_season >= :f) c "
                    "GROUP BY college ORDER BY count(*) DESC, college LIMIT 40"
                ),
                {"f": FIRST_SEASON},
            )
        )
    return [""]


def _label(db: Session, kind: str, value: str) -> str:
    if kind == "team":
        name = db.scalar(text("SELECT name FROM teams WHERE team_id = :t"), {"t": value})
        return f"Played for the {name}"
    return {
        "all_time": "Anyone since 1999",
        "theme": f"A {value.lower()} word in the name",
        "decade": f"Played in the {value}",
        "college": f"Went to {value}",
    }[kind]


def choose(
    db: Session, kind: str, value: str | None = None, difficulty: str = "medium"
) -> dict[str, Any]:
    """A constraint that every slot can be filled under; `surprise` picks the kind too."""
    famous = tiers.pool(db, difficulty) if difficulty == "easy" else None
    cutoff = info(db).cutoff
    kinds = random.sample(KINDS, len(KINDS)) if kind == "surprise" else [kind]
    tried = 0
    for k in kinds:
        values = _values(db, k, cutoff)
        if value is not None:
            values = [v for v in values if v == value]
        for v in random.sample(values, len(values)):
            tried += 1
            if tried > TRIES:
                break
            c = {"type": k, "value": v}
            found = pool(db, c, cutoff)
            if possible(found) and well_known(found, famous, list(SLOTS), set()):
                return c | {"label": _label(db, k, v), "cutoff": cutoff}
    raise NoValidConstraint


def optimal(players: dict[str, Candidate]) -> dict[str, Candidate]:
    """The best lineup. Filling the single-position slots first and FLEX from what is left is
    exact, because FLEX accepts every group the other three offense slots draw from."""
    best = sorted(players.values(), key=lambda p: (-p.value, p.player_id))
    lineup: dict[str, Candidate] = {}
    used: set[str] = set()
    for slot in [s for s in SLOTS if s != "FLEX"] + ["FLEX"]:
        p = next((p for p in best if p.group in SLOTS[slot] and p.player_id not in used), None)
        if p:
            lineup[slot] = p
            used.add(p.player_id)
    return {s: lineup[s] for s in SLOTS if s in lineup}


def score(players: dict[str, Candidate], picks: dict[str, str]) -> dict[str, Any]:
    best = optimal(players)
    top = {
        slot: max((p.value for p in players.values() if p.group in groups), default=0)
        for slot, groups in SLOTS.items()
    }
    lineup = []
    for slot in SLOTS:
        p = players.get(picks.get(slot, ""))
        lineup.append(
            {
                "slot": slot,
                "name": p.name if p else None,
                "value": round(p.value, 1) if p else 0,
                "share": round(100 * p.value / top[slot]) if p and top[slot] else 0,
            }
        )
    mine = sum(players[pid].value for pid in picks.values() if pid in players)
    total = sum(p.value for p in best.values())
    return {
        "percent": round(100 * mine / total, 1) if total else 0.0,
        "lineup": lineup,
        "optimal": [
            {"slot": s, "name": p.name, "value": round(p.value, 1)} for s, p in best.items()
        ],
    }
