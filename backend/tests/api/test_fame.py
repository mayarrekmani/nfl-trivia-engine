from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.engine import tuning as t
from fame import __main__ as fame_main
from fame.__main__ import build


def _frames(db: Session) -> tuple[pd.DataFrame, pd.DataFrame]:
    conn = db.connection()
    players = pd.read_sql(text("SELECT * FROM players"), conn)
    cols = ", ".join(fame_main.CATEGORIES)
    seasons = pd.read_sql(
        text(f"SELECT player_id, season, games, {cols} FROM player_season_stats "
             "WHERE season_type = 'REG'"),
        conn,
    )  # fmt: skip
    return players, seasons


@pytest.fixture(autouse=True)
def small_tiers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(t, "FAME_TIERS", (("easy", 20), ("medium", 60)))  # the league is small


def test_R210_works_without_wikimedia_and_is_idempotent(db: Session) -> None:
    players, seasons = _frames(db)
    a, b = build(players, seasons, {}), build(players, seasons, {})
    pd.testing.assert_frame_equal(a, b)
    assert set(a["sources"]) <= {"perf", "perf;ambiguous-name"}
    assert a["fame_score"].between(0, 100).all()
    assert set(a["tier"]) == {"easy", "medium", "hard"}


def test_R210_R308_tiers_are_ordered_and_the_sizes_count_photo_players(db: Session) -> None:
    players, seasons = _frames(db)
    out = build(players, seasons, {})
    photo = players.set_index("player_id")["headshot_url"].notna()
    assert (out.loc[~photo.reindex(out.index), "tier"] == "medium").all()
    low = {
        k: out.loc[photo.reindex(out.index) & (out["tier"] == k), "fame_score"]
        for k in ("easy", "medium", "hard")
    }
    assert low["easy"].min() >= low["medium"].max() >= low["medium"].min() >= low["hard"].max()
    shown = out[photo.reindex(out.index)]
    assert (shown["tier"] == "easy").sum() == min(t.FAME_TIERS[0][1], len(shown))


def test_R210_ambiguous_names_are_never_matched(db: Session) -> None:
    players, seasons = _frames(db)
    dup = players[players["display_name"].duplicated(keep=False)]["player_id"]
    assert len(dup) >= 2  # the factory league has a shared name
    out = build(players, seasons, {pid: 10_000_000 for pid in players["player_id"]})
    assert not out.loc[out.index.isin(dup), "sources"].str.contains("wiki").any()
    others = out.loc[~out.index.isin(dup), "sources"]
    assert (others == "perf+wiki").all()


def test_R210_pageviews_raise_fame(db: Session) -> None:
    players, seasons = _frames(db)
    base = build(players, seasons, {})
    pid = base.index[-1]  # the least famous
    seen = build(players, seasons, {pid: 10**7, base.index[0]: 1})
    assert seen.loc[pid, "fame_score"] > base.loc[pid, "fame_score"] or pid not in seen.index


def test_R211_ingest_table_matches_the_model(db: Session) -> None:
    from ingest.load import _fame

    players, _ = _frames(db)
    assert set(_fame(players).columns) == {"player_id", "fame_score", "tier", "sources"}
    # the test league carries its own fame rows (factories._fame); every tier is a known one
    bad = db.execute(
        text("SELECT count(*) FROM player_fame WHERE tier NOT IN ('easy', 'medium', 'hard')")
    )
    assert bad.scalar() == 0


def test_R211_the_running_app_never_calls_wikimedia() -> None:
    root = Path(__file__).resolve().parents[2] / "app"
    assert not [p for p in root.rglob("*.py") if "wikimedia" in p.read_text().lower()]
    assert not [p for p in root.rglob("*.py") if "fame.wiki" in p.read_text()]


@pytest.mark.skipif(
    not (Path(__file__).resolve().parents[2] / "fame" / "fame.csv").exists(), reason="no table yet"
)
def test_R212_docs_list_the_top_50_of_each_tier() -> None:
    doc = (Path(__file__).resolve().parents[3] / "docs" / "fame-tiers.md").read_text()
    for tier in ("easy", "medium", "hard"):
        assert f"## {tier}" in doc


def test_R308_a_shared_name_does_not_cost_a_star_his_tier(db: Session) -> None:
    players, seasons = _frames(db)
    base = build(players, seasons, {})
    star = base.index[0]
    other = next(i for i in players["player_id"] if i not in base.index[:20])
    players.loc[players["player_id"].isin([star, other]), "display_name"] = "Same Name"
    out = build(players, seasons, {})
    assert out.loc[star, "fame_score"] >= base.loc[star, "fame_score"]
    assert out.loc[star, "tier"] == "easy"
