import pandas as pd
import pytest
from sqlalchemy import Engine, text

import ingest.transform as tr
from app.nfl.names import normalize
from ingest.load import CheckFailed, run

META = {
    "players": {"release": "players", "source_updated_at": "2026-12-19 03:05:10 EST", "rows": 2},
    "stats": {"release": "stats_player", "source_updated_at": None, "rows": 3},
}


def w(player, season, week, team, st="REG", **kw):
    return {
        "player_id": player,
        "season": season,
        "week": week,
        "team": team,
        "season_type": st,
        **kw,
    }


def q(engine: Engine, sql: str) -> list[tuple]:
    with engine.connect() as c:
        return [tuple(r) for r in c.execute(text(sql))]


def test_R26_traded_player_has_every_team(make_raw, clean):
    stats = [w("P1", 2010, 1, "NE"), w("P1", 2010, 2, "NE"), w("P1", 2010, 3, "MIN")]
    run(make_raw(stats), META, clean)
    rows = q(
        clean, "select team_id, games from player_team_history where player_id='P1' order by 1"
    )
    assert rows == [("MIN", 1), ("NE", 2)]


def test_R26_relocated_team_uses_canonical_code(make_raw, clean):
    stats = [w("P1", 2005, 1, "OAK"), w("P1", 2005, 2, "SD"), w("P1", 2005, 3, "STL")]
    run(make_raw(stats), META, clean)
    assert q(clean, "select distinct team_id from player_team_history order by 1") == [
        ("LA",),
        ("LAC",),
        ("LV",),
    ]
    assert q(clean, "select home_team, away_team from games where game_id='g1'") == [("LV", "LAC")]
    assert q(clean, "select count(*) from teams") == [(5,)]


def test_R25_half_sacks_stay_exact(make_raw, clean):
    stats = [
        w("P1", 2010, 1, "NE", def_sacks=0.5),
        w("P1", 2010, 2, "NE", def_sacks=1.0),
        w("P1", 2011, 1, "NE", def_sacks=0.5),
    ]
    run(make_raw(stats), META, clean)
    rows = q(clean, "select season_through, def_sacks::text from player_career_stats order by 1")
    assert rows == [(2010, "1.5"), (2011, "2.0")]


def test_R29_regular_and_postseason_never_summed(make_raw, clean):
    stats = [w("P1", 2010, 1, "NE", passing_tds=2), w("P1", 2010, 19, "NE", "POST", passing_tds=5)]
    run(make_raw(stats), META, clean)
    assert q(clean, "select season_type, passing_tds from player_career_stats order by 1") == [
        ("POST", 5),
        ("REG", 2),
    ]


def test_R28_rerun_is_idempotent(make_raw, clean):
    raw = make_raw([w("P1", 2010, 1, "NE", passing_tds=1)])
    run(raw, META, clean)
    tables = "players player_aliases player_season_stats player_career_stats games"

    def counts() -> list[tuple]:
        return q(clean, " union all ".join(f"select count(*) from {t}" for t in tables.split()))

    first = counts()
    run(raw, META, clean)
    assert counts() == first
    assert q(clean, "select count(*) from data_imports") == [(4,)]  # audit log appends


def test_R28_corrected_row_replaces_old(make_raw, clean):
    run(make_raw([w("P1", 2010, 1, "NE", passing_tds=1)]), META, clean)
    run(make_raw([w("P1", 2010, 1, "NE", passing_tds=3)]), META, clean)
    assert q(clean, "select passing_tds from player_career_stats") == [(3,)]


def test_R28_failed_check_leaves_old_data(make_raw, clean):
    run(make_raw([w("P1", 2010, 1, "NE", passing_tds=1)]), META, clean)
    bad = make_raw([w("P1", 2010, 1, "ZZZ", passing_tds=9)])
    with pytest.raises(CheckFailed, match="unknown teams"):
        run(bad, META, clean)
    assert q(clean, "select team_id, passing_tds from player_season_stats") == [("NE", 1)]


def test_R28_career_mismatch_rolls_back_after_writing(make_raw, clean, monkeypatch):
    run(make_raw([w("P1", 2010, 1, "NE", passing_tds=1)]), META, clean)
    orig = tr.make_career

    def broken(season: pd.DataFrame) -> pd.DataFrame:
        c = orig(season)
        c["passing_tds"] += 1
        return c

    monkeypatch.setattr(tr, "make_career", broken)
    with pytest.raises(CheckFailed, match="career totals"):
        run(make_raw([w("P1", 2010, 1, "NE", passing_tds=7)]), META, clean)
    assert q(clean, "select passing_tds from player_season_stats") == [(1,)]


def test_R24_duplicate_player_ids_refused(make_raw, clean):
    raw = make_raw([w("P1", 2010, 1, "NE")], players=["P1", "P1"])
    with pytest.raises(CheckFailed, match="duplicate"):
        run(raw, META, clean)


def test_R24_unknown_player_stats_are_counted_not_loaded(make_raw, clean):
    stats = [w("P1", 2010, i, "NE") for i in range(1, 200)] + [w("GHOST", 2010, 1, "NE")]
    t = run(make_raw(stats), META, clean)
    assert t.orphan_rows == 1
    assert q(clean, "select count(*) from player_season_stats where player_id='GHOST'") == [(0,)]


def test_R24_aliases_resolve_and_may_be_ambiguous(make_raw, clean):
    raw = make_raw([w("P1", 2010, 1, "NE")])
    raw["players"].loc[1, ["display_name", "last_name"]] = ["Tj Player0", "Player0"]
    run(raw, META, clean)
    key = normalize("T.J. Player0")
    sql = f"select player_id from player_aliases where normalized='{key}' order by 1"
    assert q(clean, sql) == [("P1",), ("P2",)]
    assert q(clean, "select player_id from player_aliases where normalized='tj player1'") == []


def test_R28_refresh_keeps_answers_and_provenance(make_raw, clean):
    from sqlalchemy.orm import Session

    from app.db.models import GameSession, Question, UserAnswer

    run(make_raw([w("P1", 2010, 1, "NE", passing_tds=1)]), META, clean)
    prov = {"release": "stats_player", "cutoff": 2010, "season_type": "REG"}
    with Session(clean) as s, s.begin():
        gs = GameSession(mode="random_generator")
        s.add(gs)
        s.flush()
        qn = Question(session_id=gs.id, mode="random_generator", payload={}, provenance=prov)
        s.add(qn)
        s.flush()
        s.add(UserAnswer(question_id=qn.id, submitted="P1", player_id="P1", result="accepted"))
    run(make_raw([w("P1", 2010, 1, "NE", passing_tds=4)]), META, clean)
    assert q(clean, "select player_id, result from user_answers") == [("P1", "accepted")]
    assert q(clean, "select passing_tds from player_career_stats") == [(4,)]
    with Session(clean) as s:
        assert s.query(Question).one().provenance == prov


def test_R29_game_type_is_kept_and_season_type_derived(make_raw, clean):
    run(make_raw([w("P1", 2010, 1, "NE")]), META, clean)
    rows = q(clean, "select game_id, game_type, season_type from games order by 1")
    assert rows == [("g1", "REG", "REG"), ("g2", "SB", "POST")]


def test_R7_only_retired_or_long_absent_players_are_inactive(make_raw):
    ids = ["INJ", "CUT", "RET", "LASTYEAR", "GONE"]
    raw = make_raw(
        [w(p, 2026, 1, "NE") for p in ids[:3]]
        + [w("LASTYEAR", 2025, 1, "NE"), w("GONE", 2024, 1, "NE")],
        players=ids,
    )
    raw["players"]["status"] = ["RES", "CUT", "RET", "ACT", "ACT"]
    p = tr.transform(raw).players.set_index("player_id").active
    assert p.to_dict() == {
        "INJ": True, "CUT": True, "RET": False, "LASTYEAR": True, "GONE": False
    }  # fmt: skip


def test_R25_duplicate_weekly_row_is_refused(make_raw, clean):
    raw = make_raw([w("P1", 2010, 1, "NE"), w("P1", 2010, 1, "NE")])
    with pytest.raises(CheckFailed, match="duplicate weekly"):
        run(raw, META, clean)


def test_R25_rows_without_a_team_are_counted(make_raw):
    t = tr.transform(make_raw([w("P1", 2010, 1, "NE"), w("P1", 2010, 2, None)]))
    assert t.no_team_rows == 1
    assert t.season_stats.games.tolist() == [1]


def test_R2_short_and_formal_first_names_are_aliases():
    p = {
        "display_name": "Matthew Stafford", "first_name": "John", "last_name": "Stafford",
        "common_first_name": "Matthew", "football_name": None, "suffix": None,
    }  # fmt: skip
    assert {"Matt Stafford", "Matthew Stafford", "John Stafford"} <= tr.alias_names(p)


def test_R44_tackles_are_solo_plus_shared_plus_assists(make_raw, clean):
    rows = [
        w("P1", 2010, 1, "NE") | {"def_tackles_solo": 5, "def_tackles_with_assist": 2},
        w("P1", 2010, 2, "NE", def_fumbles_forced=1.0) | {"def_tackle_assists": 3},
    ]
    run(make_raw(rows), META, clean)
    got = q(clean, "select def_tackles, def_fumbles_forced from player_career_stats")
    assert [tuple(r) for r in got] == [(10, 1)]


def test_R44_ingest_keeps_working_before_the_migration(make_raw, clean):
    with clean.begin() as c:
        c.execute(text("ALTER TABLE player_season_stats DROP COLUMN def_tackles"))
        c.execute(text("ALTER TABLE player_career_stats DROP COLUMN def_tackles"))
    try:
        run(make_raw([w("P1", 2010, 1, "NE")]), META, clean)
        assert len(q(clean, "select 1 from player_career_stats")) == 1
    finally:
        with clean.begin() as c:
            for t in ("player_season_stats", "player_career_stats"):
                c.execute(text(f"ALTER TABLE {t} ADD COLUMN def_tackles integer"))
