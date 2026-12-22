"""Eligibility, always evaluated in SQL from season and team-history rows.

Values come from player_season_stats summed over the counted seasons (the career table is only the
audited aggregate), so career and season scope share one query and the cutoff is just the range end.
`rules` is the dict stored in questions.payload["rules"]; nothing here reads client input.
"""

from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.nfl.categories import CATEGORIES

Rules = dict[str, Any]


def num(v: Any) -> int | float:
    v = Decimal(v or 0)
    return int(v) if v == v.to_integral_value() else float(v)


def team_seasons(rules: Rules) -> tuple[int, int]:
    """R313, the team rule: a single-season question means the team of that season; anything else
    means any season in the range. Text, answer set and validator all read this."""
    if rules["scope"] == "season":
        return rules["season"], rules["season"]
    r0, r1 = rules["season_range"]
    return r0, r1


def _base(
    rules: Rules, threshold: float, ids: list[str] | None, with_team: bool
) -> tuple[str, dict[str, Any]]:
    col = CATEGORIES[rules["category"]].key  # whitelisted key, safe to interpolate
    h0, h1 = team_seasons(rules)
    r0, r1 = rules["season_range"]
    a0, a1 = (rules["season"], rules["season"]) if rules["scope"] == "season" else (r0, r1)
    params: dict[str, Any] = {
        "a0": a0, "a1": a1, "h0": h0, "h1": h1, "types": rules["types"],
        "groups": rules["positions"], "thr": threshold,
        "excl": rules.get("exclude_player_id") or "",
        "ids": ids, "team": rules.get("team"), "pool": rules.get("pool"),
    }  # fmt: skip
    best = rules["scope"] == "any_season"  # the best single season, not the range's total
    season = ", s.season" if best else ""
    sql = f"""WITH t0 AS (
  SELECT s.player_id, SUM(s.{col}) AS val FROM player_season_stats s
  JOIN players p ON p.player_id = s.player_id
  WHERE s.season BETWEEN :a0 AND :a1 AND s.season_type = ANY(:types)
    AND p.position_group = ANY(:groups) AND s.player_id <> :excl
    {"AND s.player_id = ANY(:ids)" if ids is not None else ""}
    {"AND s.player_id = ANY(:pool)" if rules.get("pool") else ""}
  GROUP BY s.player_id{season} HAVING SUM(s.{col}) >= :thr AND SUM(s.{col}) > 0
), v AS (
  SELECT player_id, MAX(val) AS val FROM t0 GROUP BY player_id
), h AS (
  SELECT DISTINCT v.player_id, t.team_id FROM v
  JOIN player_team_history t ON t.player_id = v.player_id
  WHERE t.season BETWEEN :h0 AND :h1 AND t.season_type = ANY(:types)
    {"AND t.team_id = :team" if with_team else ""}
)"""
    return sql, params


def eligible(
    db: Session, rules: Rules, *, ids: list[str] | None = None, limit: int | None = None
) -> list[tuple[str, int | float]]:
    sql, p = _base(rules, rules["threshold"], ids, rules.get("team") is not None)
    join = "JOIN h ON h.player_id = v.player_id" if rules.get("team") else ""
    q = f"{sql} SELECT v.player_id, v.val FROM v {join} ORDER BY v.val DESC, v.player_id"
    if limit:
        q += f" LIMIT {int(limit)}"
    return [(r[0], num(r[1])) for r in db.execute(text(q), p)]


def count(db: Session, rules: Rules) -> int:
    sql, p = _base(rules, rules["threshold"], None, rules.get("team") is not None)
    join = "JOIN h ON h.player_id = v.player_id" if rules.get("team") else ""
    return int(db.scalar(text(f"{sql} SELECT COUNT(*) FROM v {join}"), p) or 0)


def count_by_team(db: Session, rules: Rules) -> dict[str, int]:
    sql, p = _base(rules, rules["threshold"], None, False)
    q = f"{sql} SELECT h.team_id, COUNT(*) FROM v JOIN h ON h.player_id = v.player_id GROUP BY 1"
    return {r[0]: int(r[1]) for r in db.execute(text(q), p)}


def distribution(db: Session, rules: Rules) -> list[tuple[str, int | float]]:
    """Every player with a value above zero in the scope, ascending."""
    sql, p = _base(rules, 0, None, False)
    return [
        (r[0], num(r[1]))
        for r in db.execute(text(f"{sql} SELECT player_id, val FROM v ORDER BY val, player_id"), p)
    ]


def player_info(db: Session, rules: Rules, player_id: str) -> tuple[int | float, bool]:
    """The named player's value in the scope, and whether they participated for the team."""
    col = CATEGORIES[rules["category"]].key
    r0, r1 = rules["season_range"]
    a0, a1 = (rules["season"], rules["season"]) if rules["scope"] == "season" else (r0, r1)
    h0, h1 = team_seasons(rules)
    p = {"pid": player_id, "a0": a0, "a1": a1, "h0": h0, "h1": h1, "types": rules["types"]}
    one = ", season" if rules["scope"] == "any_season" else ""
    val = db.scalar(
        text(
            f"SELECT MAX(v) FROM (SELECT SUM({col}) AS v FROM player_season_stats "
            "WHERE player_id = :pid AND season BETWEEN :a0 AND :a1 "
            f"AND season_type = ANY(:types) GROUP BY player_id{one}) x"
        ),
        p,
    )
    if not rules.get("team"):
        return num(val), True
    played = db.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM player_team_history WHERE player_id = :pid "
            "AND team_id = :team AND season BETWEEN :h0 AND :h1 AND season_type = ANY(:types))"
        ),
        {**p, "team": rules["team"]},
    )
    return num(val), bool(played)


def famous(db: Session, rules: Rules, pool: list[str] | None) -> int:
    """Eligible players inside a fame pool; picks a challenge, never judges a guess."""
    return count(db, rules | {"pool": pool}) if pool else 10**9
