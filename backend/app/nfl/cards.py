"""Player cards. A card is a player someone named in a paid round; nothing extra is stored.

Rarity: within a position group, players are ranked by their best career category (then games).
The better known the player, the more common the card.
"""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.engine import tuning as t
from app.nfl.categories import available
from app.nfl.pictures import pictures

TIERS = ("Common", "Uncommon", "Rare", "Epic", "Legendary")
# the three numbers a card leads with, by position
MAIN = {
    "QB": ("passing_yards", "passing_tds", "rushing_yards"),
    "RB": ("rushing_yards", "rushing_tds", "receiving_yards"),
    "WR": ("receptions", "receiving_yards", "receiving_tds"),
    "TE": ("receptions", "receiving_yards", "receiving_tds"),
    "DL": ("def_sacks", "def_tackles", "def_fumbles_forced"),
    "LB": ("def_tackles", "def_sacks", "def_interceptions"),
    "DB": ("def_interceptions", "def_tackles", "def_fumbles_forced"),
}


def tier(prominence: float) -> str:
    """`prominence` is the share of the position group this player ranks above."""
    pairs = zip(TIERS, t.CARD_TIERS, strict=False)
    return next((n for n, floor in pairs if prominence >= floor), TIERS[-1])


def owned(db: Session, progress_id: object) -> list[str]:
    """Players named before cards came only from packs, newest first. Nothing is added to this:
    every round claimed now is marked `no_card`."""
    rows = db.execute(
        text(
            "SELECT a.player_id FROM user_answers a JOIN xp_awards x "
            "ON x.question_id = a.question_id JOIN questions q ON q.id = a.question_id "
            "WHERE x.progress_id = :p AND a.result = 'correct' AND NOT q.payload ? 'no_card' "
            "AND a.player_id IS NOT NULL "
            "GROUP BY a.player_id ORDER BY MIN(a.created_at) DESC, a.player_id"
        ),
        {"p": progress_id},
    )
    return [r[0] for r in rows]


def _group(db: Session, group: str, ids: list[str]) -> dict[str, dict[str, Any]]:
    """Prominence and career lines for the wanted players of one position group."""
    cats = [c for c in available().values() if group in c.positions]
    sums = "".join(f", SUM(s.{c.key}) AS {c.key}" for c in cats)
    ranks = (
        " UNION ALL ".join(
            f"SELECT player_id, PERCENT_RANK() OVER (ORDER BY {c.key}) AS pr "
            f"FROM t WHERE {c.key} > 0"
            for c in cats
        )
        or "SELECT player_id, 0.0 AS pr FROM t"
    )
    sql = f"""WITH t AS (
  SELECT p.player_id, SUM(s.games) AS games{sums} FROM players p
  JOIN player_season_stats s ON s.player_id = p.player_id
  WHERE p.position_group = :g AND s.season_type = 'REG' GROUP BY p.player_id
), r AS ({ranks}), best AS (SELECT player_id, MAX(pr) AS pr FROM r GROUP BY player_id
), ranked AS (
  SELECT t.*, PERCENT_RANK() OVER (ORDER BY COALESCE(b.pr, 0), t.games) AS prominence
  FROM t LEFT JOIN best b ON b.player_id = t.player_id
) SELECT * FROM ranked WHERE player_id = ANY(:ids)"""
    out = {}
    for r in db.execute(text(sql), {"g": group, "ids": ids}).mappings():
        main = {c.key: c for c in cats}
        lines = [
            f"{main[k].label}: {float(r[k]):,.10g}"
            for k in MAIN.get(group, ())
            if k in main and r[k]
        ]
        out[r["player_id"]] = {
            "tier": tier(float(r["prominence"])),
            "stats": [f"Games: {r['games']}", *lines],
        }
    return out


def build(db: Session, ids: list[str]) -> list[dict[str, Any]]:
    """Cards for these players, in the order given."""
    if not ids:
        return []
    people = {
        r["player_id"]: r
        for r in db.execute(
            text(
                "SELECT player_id, display_name, position_group, first_season, "
                "last_season FROM players WHERE player_id = ANY(:ids)"
            ),
            {"ids": ids},
        ).mappings()
    }
    rows = db.execute(
        text(
            "SELECT DISTINCT ON (h.player_id) h.player_id, t.name FROM (SELECT player_id, "
            "team_id, SUM(games) AS games FROM player_team_history WHERE player_id = ANY(:ids) "
            "GROUP BY player_id, team_id) h JOIN teams t ON t.team_id = h.team_id "
            "ORDER BY h.player_id, h.games DESC, t.name"
        ),
        {"ids": ids},
    )
    teams = {r[0]: r[1] for r in rows}
    faces = pictures(db, ids)
    facts: dict[str, dict[str, Any]] = {}
    for group in {p["position_group"] for p in people.values()}:
        facts |= _group(db, group, ids)
    return [
        {
            "player_id": i,
            "name": p["display_name"],
            "position": p["position_group"],
            "team": teams.get(i),
            "years": f"{p['first_season']} to {p['last_season']}",
            "headshot_url": faces[i]["picture"],
            "credit": faces[i]["credit"],
            "credit_url": faces[i]["credit_url"],
        }
        | facts.get(i, {"tier": TIERS[-1], "stats": []})
        for i in ids
        if (p := people.get(i))
    ]


def completion(db: Session, ids: list[str]) -> dict[str, list[dict[str, Any]]]:
    """How much of each position group and each team the collection holds."""
    positions = db.execute(
        text(
            "SELECT p.position_group AS key, COUNT(*) FILTER (WHERE p.player_id = ANY(:ids)) "
            "AS owned, COUNT(*) AS total FROM players p WHERE p.position_group IS NOT NULL AND "
            "EXISTS (SELECT 1 FROM player_season_stats s WHERE s.player_id = p.player_id) "
            "GROUP BY p.position_group ORDER BY p.position_group"
        ),
        {"ids": ids},
    )
    teams = db.execute(
        text(
            "SELECT t.name AS key, COUNT(DISTINCT h.player_id) FILTER "
            "(WHERE h.player_id = ANY(:ids)) AS owned, COUNT(DISTINCT h.player_id) AS total "
            "FROM player_team_history h JOIN teams t ON t.team_id = h.team_id "
            "GROUP BY t.name ORDER BY t.name"
        ),
        {"ids": ids},
    )
    return {
        "positions": [dict(r) for r in positions.mappings()],
        "teams": [dict(r) for r in teams.mappings()],
    }
