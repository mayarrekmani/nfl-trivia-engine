"""Career Detective: one hidden player, described by clues that are released one at a time.

Prominence is the player's best career category total as a percentile among the eligible players
of the same position group, cut into bands that do not overlap. Only players whose
whole career is in the data (rookie season 1999 or later), who have every clue and a real
headshot are eligible.
"""

import random
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import GameSession, Player, PlayerBio, Question, Team
from app.engine import rounds
from app.nfl import tiers
from app.nfl.categories import ID_BANDS, available
from app.nfl.data import FIRST_SEASON, info
from app.nfl.generation import NoValidCombination, provenance, recent

KINDS = ("stats", "teams", "draft", "college", "body", "photo")
BANDS = ID_BANDS  # half-open: [low, high), and the top band includes 1.0
BASE, CLUE_COST, WRONG_COST, FLOOR, MAX_WRONG = 100, 15, 10, 10, 5


def points(multiplier: float, clues: int, wrong: int) -> int:
    return round(max(FLOOR, BASE - CLUE_COST * (clues - 1) - WRONG_COST * wrong) * multiplier)


def _pick(db: Session, tier: str, cutoff: int, avoid: list[str]) -> str:
    lo, hi = BANDS[tier]
    famous = tiers.pool(db, tier)
    if famous is not None:
        lo, hi = 0.0, 1.0
    cats = available().values()
    groups = sorted({g for c in cats for g in c.positions})
    random.shuffle(groups)
    for excluded in (avoid, []):
        for g in groups:
            mine = [c for c in cats if g in c.positions]
            sums = ", ".join(f"SUM(s.{c.key}) AS {c.key}" for c in mine)
            ranks = " UNION ALL ".join(
                f"SELECT player_id, PERCENT_RANK() OVER (ORDER BY {c.key}) AS pr FROM t "
                f"WHERE {c.key} > 0"
                for c in mine
            )
            sql = f"""WITH t AS (
  SELECT p.player_id, {sums} FROM players p
  JOIN player_bio b ON b.player_id = p.player_id
  JOIN player_season_stats s ON s.player_id = p.player_id
  WHERE p.headshot_url IS NOT NULL AND strpos(p.headshot_url, p.player_id) = 0
    AND p.position_group = :g
    AND b.rookie_season >= :first AND b.college IS NOT NULL AND b.height IS NOT NULL
    AND b.weight IS NOT NULL AND b.jersey_number IS NOT NULL
    -- 0 was not a legal number from 1973 to 2022: there it means the source has none
    AND (b.jersey_number <> 0 OR COALESCE(p.last_season, 0) >= 2023)
    AND (b.draft_year IS NULL OR (b.draft_round IS NOT NULL AND b.draft_pick IS NOT NULL))
    AND (CAST(:pool AS text[]) IS NULL OR p.player_id = ANY(:pool))
    AND s.season <= :cutoff AND s.season_type = 'REG'
  GROUP BY p.player_id
), r AS ({ranks}), best AS (
  SELECT player_id, MAX(pr) AS pr FROM r GROUP BY player_id
) SELECT player_id FROM best WHERE pr >= :lo AND (pr < :hi OR :hi >= 1)
  AND player_id <> ALL(:avoid) ORDER BY random() LIMIT 1"""
            params = {"g": g, "first": FIRST_SEASON, "cutoff": cutoff, "lo": lo, "hi": hi,
                      "avoid": excluded, "pool": famous}  # fmt: skip
            if pid := db.scalar(text(sql), params):
                return str(pid)
    raise NoValidCombination


def _stat_lines(db: Session, p: Player, cutoff: int) -> list[str]:
    cats = [c for c in available().values() if p.position_group in c.positions]
    sums = ", ".join(f"SUM({c.key}) AS {c.key}" for c in cats)
    r = (
        db.execute(
            text(
                f"SELECT MIN(season) AS first, MAX(season) AS last, SUM(games) AS games, {sums} "
                "FROM player_season_stats WHERE player_id = :p AND season <= :c "
                "AND season_type = 'REG'"
            ),
            {"p": p.player_id, "c": cutoff},
        )
        .mappings()
        .one()
    )
    lines = [f"Regular season, {r['first']} to {r['last']}", f"Games with a stat: {r['games']}"]
    return lines + [f"{c.label}: {float(r[c.key]):,.10g}" for c in cats if r[c.key]]


def _clues(db: Session, pid: str, cutoff: int) -> list[dict[str, Any]]:
    p = db.get_one(Player, pid)
    b = db.get_one(PlayerBio, pid)
    teams = sorted(
        db.scalars(
            select(Team.name).where(
                Team.team_id.in_(
                    text(
                        "SELECT team_id FROM player_team_history "
                        "WHERE player_id = :p AND season <= :c"
                    ).bindparams(p=pid, c=cutoff)
                )
            )
        )
    )
    drafted = (
        f"{b.draft_year}, round {b.draft_round}, pick {b.draft_pick}"
        if b.draft_year
        else "Undrafted"
    )
    assert b.height is not None and b.college is not None
    body = [
        f"Height: {b.height // 12} ft {b.height % 12} in",
        f"Weight: {b.weight} lb",
        f"Jersey number: {b.jersey_number}",
    ]
    content: dict[str, tuple[str, list[str]]] = {
        "stats": ("Career", _stat_lines(db, p, cutoff)),
        "teams": ("Teams, in no particular order", teams),
        "draft": ("Draft", [drafted]),
        "college": ("College", [b.college]),
        "body": ("Height, weight and number", body),
        "photo": ("Photo", []),
    }
    return [
        {"kind": k, "title": content[k][0], "lines": content[k][1],
         "image": p.headshot_url if k == "photo" else None}
        for k in KINDS
    ]  # fmt: skip


def start(db: Session, session: GameSession, st: dict[str, Any]) -> Question:
    ctx = info(db)
    levels = random.sample(list(BANDS), 4) if st["difficulty"] == "random" else [st["difficulty"]]
    avoid = recent(db, session)[1]
    for tier in levels:
        try:
            pid = _pick(db, tier, ctx.cutoff, avoid)
            break
        except NoValidCombination:
            if tier == levels[-1]:
                raise
    clues = _clues(db, pid, ctx.cutoff)
    rules = {"percentile_band": list(BANDS[tier]), "cutoff": ctx.cutoff}
    prov = provenance(ctx, st, None, rules)
    payload = {
        "public": {
            "mode": "career_detective",
            "difficulty": tier,
            "round_type": "single",
            "prompt": "Who is this player?",
            "rules_text": (
                f"Each extra clue costs {CLUE_COST} points and each wrong guess {WRONG_COST}, "
                f"before the difficulty multiplier. Statistics run through {ctx.cutoff}."
            ),
            "clues": clues[:1],
        },
        "clues": clues,
        "target_player_id": pid,
        "provenance": prov,
        "round": {"round_type": "single", "time_limit": 0, "max_attempts": MAX_WRONG,
                  "ends_on_correct": True},
    }  # fmt: skip
    return rounds.new_question(db, session, "career_detective", payload, prov, "single", 0)


def next_clue(q: Question) -> list[dict[str, Any]] | None:
    """Release one more clue on a locked, open question. None when all are out."""
    shown = len(q.payload["public"]["clues"])
    if shown == len(q.payload["clues"]):
        return None
    clues: list[dict[str, Any]] = q.payload["clues"][: shown + 1]
    q.payload = q.payload | {"public": q.payload["public"] | {"clues": clues}}
    return clues
