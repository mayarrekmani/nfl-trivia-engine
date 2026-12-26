"""Seed the `trivia_e2e` database for Playwright with the synthetic league. Safe to run repeatedly.

    python tests/seed_e2e.py              drop and recreate trivia_e2e, then load the league
    python tests/seed_e2e.py --dump FILE  write the seeded league as JSON for the e2e tests
    python tests/seed_e2e.py --give ID    give that anonymous player every card, fully upgraded
    python tests/seed_e2e.py --answer ID  print who that photo round is, as JSON

E2E_DB overrides the database name (it must start with trivia_e2e), so two runs can coexist.
The script only ever connects to `postgres` and that database, never to the development one.
"""

import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

from factories import build_league_once  # noqa: E402
from sqlalchemy import Engine, create_engine, insert, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.config import settings  # noqa: E402
from app.db.models import Base, Card  # noqa: E402
from catalogue.build import build  # noqa: E402

NAME = os.environ.get("E2E_DB", "trivia_e2e")
assert NAME.startswith("trivia_e2e"), "the seed only ever writes trivia_e2e*"
STAT_COLUMNS = (
    "games passing_tds passing_yards passing_interceptions rushing_tds rushing_yards receptions "
    "receiving_tds receiving_yards def_sacks def_interceptions def_tackles def_fumbles_forced"
).split()


def dump(path: str) -> None:
    sums = ", ".join(f"sum({c}) as {c}" for c in STAT_COLUMNS)
    sql = {
        "players": "select player_id, display_name, position_group, active, headshot_url, "
        "first_season, last_season from players",
        "stats": f"select player_id, season, season_type, {sums} "
        "from player_season_stats group by 1, 2, 3",
        "history": "select distinct player_id, team_id, season, season_type "
        "from player_team_history",
    }
    eng = create_engine(make_url(settings.database_url).set(database=NAME))
    with eng.connect() as c:
        out = {k: [dict(r) for r in c.execute(text(q)).mappings()] for k, q in sql.items()}
    Path(path).write_text(json.dumps(out, default=float), encoding="utf-8")


def give(player: str) -> None:
    """For playthroughs that need a strong squad; only ever writes the e2e database."""
    eng = create_engine(make_url(settings.database_url).set(database=NAME))
    with eng.begin() as c:
        c.execute(
            text(
                "INSERT INTO card_inventory (progress_id, card_id, quantity, level, source) "
                "SELECT :p, card_id, 1, 3, 'pack' FROM cards "
                "ON CONFLICT (progress_id, card_id) DO UPDATE SET level = 3"
            ),
            {"p": player},
        )
    eng.dispose()


def answer(challenge: str) -> None:
    """So a playthrough can get a hard photo round right; reads the e2e database only."""
    eng = create_engine(make_url(settings.database_url).set(database=NAME))
    with eng.connect() as c:
        row = c.execute(
            text(
                "SELECT p.player_id, p.display_name FROM questions q JOIN players p "
                "ON p.player_id = q.payload->>'target_player_id' WHERE q.id = :q"
            ),
            {"q": challenge},
        ).one()
    print(json.dumps({"player_id": row.player_id, "name": row.display_name}))
    eng.dispose()


def rollcall_list(eng: Engine) -> None:
    """One short Roll Call list of players the tests can name without ambiguity."""
    sql = (
        "SELECT DISTINCT p.player_id, p.display_name FROM players p JOIN player_aliases a "
        "ON a.player_id = p.player_id AND a.alias = p.display_name WHERE (SELECT count(*) "
        "FROM player_aliases b WHERE b.normalized = a.normalized) = 1 ORDER BY 1 LIMIT 6"
    )
    with eng.connect() as c:
        answers = [
            {"player_id": pid, "name": name, "hint": "Player"} for pid, name in c.execute(text(sql))
        ]
    puzzle = {
        "id": "e2e", "family": "top_ten", "title": "Six players to name", "hint": "Position",
        "rule": "Six players of the test league.", "source": "test data",
        "seasons": [1999, 2025], "difficulty": "Medium", "answers": answers,
    }  # fmt: skip
    Path(settings.rollcall_file).write_text(json.dumps([puzzle]), encoding="utf-8")


def seed() -> None:
    base = make_url(settings.database_url)
    admin = create_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    for attempt in range(15):  # the database container may still be starting
        try:
            with admin.connect() as c:
                c.execute(text(f'DROP DATABASE IF EXISTS "{NAME}" WITH (FORCE)'))
                c.execute(text(f'CREATE DATABASE "{NAME}"'))
            break
        except Exception:
            if attempt == 14:
                raise
            time.sleep(2)
    admin.dispose()
    eng = create_engine(base.set(database=NAME))
    Base.metadata.create_all(eng)
    build_league_once(eng)
    with eng.begin() as c:  # the catalogue, built the same way as for real data
        c.execute(insert(Card), [{k: v for k, v in x.items() if k != "team"} for x in build(c)])
    if settings.rollcall_file:
        rollcall_list(eng)
    eng.dispose()
    print(f"seeded {NAME}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--dump":
        dump(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == "--give":
        give(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == "--answer":
        answer(sys.argv[2])
    else:
        seed()
