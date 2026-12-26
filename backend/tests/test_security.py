"""R252: every table added in Phase 4 has row level security switched on."""

from sqlalchemy import create_engine, text
from test_migrations import empty, upgrade  # noqa: F401

PHASE4_TABLES = (
    "player_fame",
    "cards",
    "card_photos",
    "card_inventory",
    "wallet_ledger",
    "pack_openings",
)


def test_R252_new_tables_have_row_level_security(empty: str) -> None:  # noqa: F811
    upgrade(empty)
    eng = create_engine(empty)
    with eng.connect() as c:
        on = {
            r[0]
            for r in c.execute(
                text("SELECT relname FROM pg_class WHERE relkind = 'r' AND relrowsecurity")
            )
        }
    eng.dispose()
    assert set(PHASE4_TABLES) <= on


def test_R692_battle_tables_have_row_level_security(empty: str) -> None:  # noqa: F811
    upgrade(empty)
    eng = create_engine(empty)
    with eng.connect() as c:
        q = "SELECT relname FROM pg_class WHERE relkind = 'r' AND relrowsecurity"
        on = {r[0] for r in c.execute(text(q))}
    eng.dispose()
    assert {"battle_hands", "battle_results"} <= on


def test_R861_daily_counts_has_row_level_security(empty: str) -> None:  # noqa: F811
    upgrade(empty)
    eng = create_engine(empty)
    with eng.connect() as c:
        q = "SELECT relrowsecurity FROM pg_class WHERE relname = 'daily_counts'"
        on = c.execute(text(q)).scalar()
    eng.dispose()
    assert on


def test_R928_question_reports_has_row_level_security(empty: str) -> None:  # noqa: F811
    upgrade(empty)
    eng = create_engine(empty)
    with eng.connect() as c:
        q = "SELECT relrowsecurity FROM pg_class WHERE relname = 'question_reports'"
        on = c.execute(text(q)).scalar()
    eng.dispose()
    assert on


def test_R1050_rollcall_attempts_have_row_level_security(empty: str) -> None:  # noqa: F811
    upgrade(empty)
    eng = create_engine(empty)
    with eng.connect() as c:
        q = "SELECT relrowsecurity FROM pg_class WHERE relname = 'rollcall_attempts'"
        on = c.execute(text(q)).scalar()
    eng.dispose()
    assert on
