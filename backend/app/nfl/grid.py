"""The 3x3 grid: a player in a cell must meet its row and its column.

Criteria are team played for, a career regular-season milestone, draft round 1 or undrafted, a
college and a position, all through the cutoff. Membership is decided here, in one place, both
when a grid is built and when a guess is checked.
"""

import math
import random
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.nfl import tiers

MIN_CELL = 3
GUESSES = 9
TRIES = 3000
POSITIONS = {"QB": "Quarterback", "RB": "Running back", "WR": "Wide receiver",
             "TE": "Tight end", "DL": "Defensive lineman", "LB": "Linebacker",
             "DB": "Defensive back"}  # fmt: skip
MILESTONES = {
    "passing_yards": (20000, "passing yards"),
    "passing_tds": (100, "passing TDs"),
    "rushing_yards": (5000, "rushing yards"),
    "rushing_tds": (30, "rushing TDs"),
    "receptions": (400, "receptions"),
    "receiving_yards": (6000, "receiving yards"),
    "receiving_tds": (40, "receiving TDs"),
    "def_sacks": (50, "sacks"),
    "def_interceptions": (20, "interceptions"),
    "def_tackles": (500, "tackles"),
    "def_fumbles_forced": (15, "forced fumbles"),
}
# fixed list of colleges with many players in the data, with the two colours of the crest we draw
COLLEGE_COLORS = {
    "Alabama": ("#9E1B32", "#FFFFFF"), "Ohio State": ("#BB0000", "#A7B1B7"),
    "LSU": ("#461D7C", "#FDD023"), "Georgia": ("#BA0C2F", "#000000"),
    "Florida": ("#0021A5", "#FA4616"), "Michigan": ("#00274C", "#FFCB05"),
    "Miami": ("#005030", "#F47321"), "USC": ("#990000", "#FFC72C"),
    "Notre Dame": ("#0C2340", "#C99700"), "Texas": ("#BF5700", "#FFFFFF"),
    "Oklahoma": ("#841617", "#FDF9D8"), "Penn State": ("#041E42", "#FFFFFF"),
}  # fmt: skip
COLLEGES = list(COLLEGE_COLORS)


def crest_colors(db: Session, kind: str, value: str) -> tuple[str | None, str | None]:
    """The two colours of a team's or college's crest; (None, None) for other criteria."""
    if kind == "college":
        return COLLEGE_COLORS.get(value, (None, None))
    if kind == "team":
        q = text("SELECT color, color2 FROM teams WHERE team_id = :t")
        if row := db.execute(q, {"t": value}).first():
            return row.color, row.color2
    return None, None


class NoValidGrid(Exception):
    pass


@dataclass(frozen=True)
class Criterion:
    kind: str  # team | milestone | draft | college | position
    value: str
    label: str


def memberships(db: Session, cutoff: int, ids: list[str] | None = None) -> dict[str, set[str]]:
    """Player ID to the criterion keys ("kind:value") that player meets."""
    only = "AND player_id = ANY(:ids)" if ids is not None else ""
    params = {"c": cutoff, "ids": ids}
    out: dict[str, set[str]] = {}
    sums = ", ".join(f"SUM({c}) AS {c}" for c in MILESTONES)
    for r in db.execute(
        text(
            f"SELECT player_id, {sums} FROM player_season_stats "
            f"WHERE season_type = 'REG' AND season <= :c {only} GROUP BY player_id"
        ),
        params,
    ).mappings():
        out[r["player_id"]] = {
            f"milestone:{k}" for k, (n, _) in MILESTONES.items() if (r[k] or 0) >= n
        }
    for pid, team in db.execute(
        text(
            f"SELECT DISTINCT player_id, team_id FROM player_team_history WHERE season <= :c {only}"
        ),
        params,
    ):
        if pid in out:
            out[pid].add(f"team:{team}")
    where = "WHERE player_id = ANY(:ids)" if ids is not None else ""
    for pid, group in db.execute(
        text(f"SELECT player_id, position_group FROM players {where}"), params
    ):
        if pid in out and group in POSITIONS:
            out[pid].add(f"position:{group}")
    for pid, college, year, rnd in db.execute(
        text(f"SELECT player_id, college, draft_year, draft_round FROM player_bio {where}"), params
    ):
        if pid in out:
            out[pid] |= {f"college:{c}" for c in (college or "").split("; ") if c}
            if year is None:
                out[pid].add("draft:undrafted")
            elif rnd == 1:
                out[pid].add("draft:round1")
    return out


def criteria(db: Session) -> list[Criterion]:
    teams = db.execute(text("SELECT team_id, name FROM teams ORDER BY team_id"))
    return [
        *(Criterion("team", t, f"Played for the {name}") for t, name in teams),
        *(Criterion("milestone", k, f"{n:,}+ {unit}") for k, (n, unit) in MILESTONES.items()),
        Criterion("draft", "round1", "Drafted in round 1"),
        Criterion("draft", "undrafted", "Undrafted"),
        *(Criterion("college", c, f"Played at {c}") for c in COLLEGES),
        *(Criterion("position", k, v) for k, v in POSITIONS.items()),
    ]


def points(eligible: int) -> int:
    """Rarer cells are worth more: 100 at the minimum, halving when four times as many fit."""
    return max(10, round(100 * math.sqrt(MIN_CELL / eligible)))


def build(db: Session, cutoff: int, rng: random.Random, difficulty: str = "hard") -> dict[str, Any]:
    """Six criteria whose nine crossings each have at least MIN_CELL eligible players."""
    member = memberships(db, cutoff)
    for d in tiers.chain(difficulty):
        try:
            return _build(db, cutoff, rng, member, tiers.pool(db, d))
        except NoValidGrid:
            continue
    raise NoValidGrid


def _build(
    db: Session,
    cutoff: int,
    rng: random.Random,
    member: dict[str, set[str]],
    famous: list[str] | None,
) -> dict[str, Any]:
    known = None if famous is None else set(famous)
    players: dict[str, set[str]] = {}  # everyone, so counts and points stay honest
    for pid, keys in member.items():
        for k in keys:
            players.setdefault(k, set()).add(pid)
    # a tier with a pool also needs enough well-known players in every cell
    seen = players if known is None else {k: v & known for k, v in players.items()}
    usable = [c for c in criteria(db) if len(seen.get(f"{c.kind}:{c.value}", ())) >= 9]
    kinds = sorted({c.kind for c in usable})
    by_kind = {k: [c for c in usable if c.kind == k] for k in kinds}
    if not usable:
        raise NoValidGrid
    for _ in range(TRIES):
        chosen: list[Criterion] = []
        while len(chosen) < 6 and len(chosen) < len(usable):
            # a kind first, so 32 teams do not crowd out the rest
            c = rng.choice(by_kind[rng.choice(kinds)])
            if c not in chosen:
                chosen.append(c)
        if len(chosen) < 6:
            break
        rows, cols = chosen[:3], chosen[3:]
        counts = [
            [len(players[f"{r.kind}:{r.value}"] & players[f"{c.kind}:{c.value}"]) for c in cols]
            for r in rows
        ]
        well_known = [
            len(seen[f"{r.kind}:{r.value}"] & seen[f"{c.kind}:{c.value}"])
            for r in rows
            for c in cols
        ]
        if min(min(row) for row in counts) >= MIN_CELL and min(well_known) >= MIN_CELL:
            return {
                "rows": [asdict(c) for c in rows],
                "cols": [asdict(c) for c in cols],
                "counts": counts,
                "cutoff": cutoff,
            }
    raise NoValidGrid


def keys_of(grid: dict[str, Any], row: int, col: int) -> set[str]:
    return {f"{c['kind']}:{c['value']}" for c in (grid["rows"][row], grid["cols"][col])}


def examples(
    db: Session, grid: dict[str, Any], squares: list[tuple[int, int]], n: int = 3
) -> dict[str, list[str]]:
    """A few players who fit each square, most recent first. One scan serves every square."""
    member = memberships(db, grid["cutoff"])
    q = text(
        "SELECT display_name FROM players WHERE player_id = ANY(:ids) "
        "ORDER BY last_season DESC NULLS LAST, display_name LIMIT :n"
    )
    out = {}
    for row, col in squares:
        want = keys_of(grid, row, col)
        ids = [p for p, keys in member.items() if want <= keys]
        out[f"{row},{col}"] = list(db.scalars(q, {"ids": ids, "n": n}))
    return out
