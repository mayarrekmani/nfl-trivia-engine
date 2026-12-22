"""python -m fame [--offline]: write backend/fame/fame.csv from the loaded database.

Idempotent: the same database and the same cached pageviews give the same file. With --offline,
or when Wikimedia cannot be reached, only the performance score is used.
"""

import argparse
import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from app.db.session import engine
from app.engine import tuning as t

from .score import CATEGORIES, combine, performance, tiers
from .wiki import views

OUT = Path(__file__).with_name("fame.csv")
DOC = Path(__file__).resolve().parents[2] / "docs" / "fame-tiers.md"
log = logging.getLogger("fame")


def build(players: pd.DataFrame, seasons: pd.DataFrame, pageviews: dict[str, int]) -> pd.DataFrame:
    # Two players sharing a name could share an article: leave both on performance alone.
    dup = players["display_name"].duplicated(keep=False)
    ambiguous = set(players.loc[dup, "player_id"])
    perf = performance(players, seasons)
    fame = combine(perf, {k: v for k, v in pageviews.items() if k not in ambiguous}, ambiguous)
    fame.loc[fame.index.isin(ambiguous), "sources"] = "perf;ambiguous-name"
    return tiers(fame, players, seasons.groupby("player_id")["games"].sum())


def review(out: pd.DataFrame, players: pd.DataFrame) -> str:
    """The top 50 of each tier, for the owner to read."""
    p = players.set_index("player_id")
    lines = ["# Fame tiers: the top 50 of each\n", "Written by `python -m fame`; do not edit.\n"]
    for tier in ("easy", "medium", "hard"):
        top = out[out["tier"] == tier].nlargest(50, "fame_score")
        lines += [
            f"\n## {tier}\n",
            "| # | Player | Pos | Last season | Fame | Sources |",
            "|---|---|---|---|---|---|",
        ]
        for i, (pid, r) in enumerate(top.iterrows(), 1):
            who = p.loc[str(pid)]
            lines.append(
                f"| {i} | {who['display_name']} | {who['position']} | {int(who['last_season'])} "
                f"| {r['fame_score']} | {r['sources']} |"
            )
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(prog="fame")
    ap.add_argument("--offline", action="store_true", help="performance only, no network")
    args = ap.parse_args()
    cols = ", ".join(CATEGORIES)
    players = pd.read_sql(text("SELECT * FROM players"), engine)
    seasons = pd.read_sql(
        text(
            f"SELECT player_id, season, games, {cols} FROM player_season_stats "
            "WHERE season_type = 'REG'"
        ),
        engine,
    )
    pageviews: dict[str, int] = {}
    if not args.offline:
        top = performance(players, seasons).nlargest(t.FAME_CANDIDATES).index
        by_id = players.set_index("player_id")["display_name"].reindex(top).dropna()
        names = {str(k): str(v) for k, v in by_id.items()}
        year = int(seasons["season"].max()) + 1
        pageviews = views(names, f"{year - 1}120100", f"{year}110100")
        if not pageviews:
            log.warning("no pageviews: Wikimedia unreachable, using performance only")
    out = build(players, seasons, pageviews)
    out.index.name = "player_id"
    out.sort_index().to_csv(OUT)
    DOC.write_text(review(out, players), encoding="utf-8")
    print(f"wrote {len(out)} rows to {OUT.name}: {out['tier'].value_counts().to_dict()}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
