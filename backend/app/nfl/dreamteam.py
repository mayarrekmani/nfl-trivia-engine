"""Dream Team: eight slots, one constraint, scored against the best lineup that was possible.

A player's value is a career regular-season total through the cutoff: PPR fantasy points for
offense, IDP points (docs/data-rules.md) for defense. A constraint limits who may be picked, not
which seasons count towards the value.
"""

import random
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.engine import tuning as tune
from app.nfl import tiers, wheel
from app.nfl.data import info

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


def roster(db: Session, cutoff: int) -> list[wheel.Row]:
    """Every player a lineup could hold, with what the constraints are judged on."""
    idp = " + ".join(f"{w} * COALESCE(SUM(s.{col}), 0)" for col, w in IDP.items())
    rows = db.execute(
        text(
            f"""WITH v AS (
  SELECT p.player_id, p.display_name, p.position_group, p.last_season,
    CASE WHEN p.position_group = ANY(:off) THEN COALESCE(SUM(s.fantasy_points_ppr), 0)
         ELSE {idp} END AS value
  FROM players p JOIN player_season_stats s ON s.player_id = p.player_id
  WHERE s.season_type = 'REG' AND s.season <= :cutoff
    AND (p.position_group = ANY(:off) OR p.position_group = ANY(:def))
  GROUP BY p.player_id
), h AS (
  SELECT player_id, array_agg(DISTINCT team_id) AS teams, array_agg(DISTINCT season) AS seasons
  FROM player_team_history WHERE season <= :cutoff GROUP BY player_id
)
SELECT v.*, h.teams, h.seasons, b.college, b.draft_year, b.draft_round, b.rookie_season,
  b.jersey_number
FROM v LEFT JOIN h ON h.player_id = v.player_id
LEFT JOIN player_bio b ON b.player_id = v.player_id
WHERE v.value > 0"""
        ),
        {"cutoff": cutoff, "off": list(OFFENSE), "def": list(DEFENSE)},
    )
    return [
        wheel.Row(
            r.player_id,
            r.display_name,
            r.position_group,
            float(r.value),
            r.last_season,
            frozenset(r.teams or ()),
            frozenset(r.seasons or ()),
            frozenset(r.college.split("; ")) if r.college else frozenset(),
            r.draft_year,
            r.draft_round,
            r.rookie_season,
            r.jersey_number,
        )  # fmt: skip
        for r in rows
    ]


def among(rows: list[wheel.Row], kind: str, value: str) -> dict[str, Candidate]:
    return {
        r.player_id: Candidate(r.player_id, r.name, r.group, r.value, r.last_season)
        for r in rows
        if wheel.matches(r, kind, value)
    }


def pool(db: Session, c: dict[str, Any], cutoff: int) -> dict[str, Candidate]:
    """Every player who may be picked under constraint `c`."""
    return among(roster(db, cutoff), c["type"], c["value"])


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


def choose(
    db: Session, kind: str, value: str | None = None, difficulty: str = "medium"
) -> dict[str, Any]:
    """A constraint that every slot can be filled under; `surprise` picks the kind too."""
    famous = tiers.pool(db, difficulty) if difficulty == "easy" else None
    cutoff = info(db).cutoff
    kinds = random.sample(KINDS, len(KINDS)) if kind == "surprise" else [kind]
    tried = 0
    rows = roster(db, cutoff)
    for k in kinds:
        values = [""] if k == "all_time" else wheel.values(db, k, rows)
        if value is not None:
            values = [v for v in values if v == value]
        for v in random.sample(values, len(values)):
            tried += 1
            if tried > TRIES:
                break
            c = {"type": k, "value": v}
            found = among(rows, k, v)
            if possible(found) and well_known(found, famous, list(SLOTS), set()):
                return c | {"label": wheel.label(db, k, v), "cutoff": cutoff}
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
