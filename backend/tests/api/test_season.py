# ruff: noqa: F811
"""R510-R516: a season is played and paid by the server only."""

import uuid

import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_leaderboard import later, player, target  # noqa: F401
from test_packs import catalogue, ledger_sum  # noqa: F401
from test_squad import squad_of

from app.db.models import CardInventory, PlayerProgress, Season, SeasonGame
from app.engine import avatar, match
from app.engine import tuning as t


@pytest.fixture
def ready(client: TestClient, db: Session, catalogue):
    """A player with a saved squad and a started season."""
    who, pid, seen = squad_of(db, catalogue)
    assert client.post("/squad/auto", headers=who).status_code == 200
    assert client.post("/season/start", headers=who).status_code == 200
    return who, pid, seen


def always(monkeypatch, win: bool) -> None:
    p = float(win)
    monkeypatch.setattr(t, "GAME_CURVE", (0.0, p, p))


def close(monkeypatch) -> None:
    """Every game a coin flip, so it has clutch moments."""
    monkeypatch.setattr(t, "GAME_CURVE", (0.0, 0.5, 0.5))


def ok(r) -> dict:
    assert r.status_code == 200, r.text
    return r.json()


def play(client, who, number=None) -> dict:
    view = ok(client.post("/season/game", headers=who))["season"]
    number = number or view["next"]["game"]
    return ok(
        client.post(
            "/season/play",
            headers=who,
            json={"season": view["number"], "game": number},
        )
    )


def test_R510_one_active_season_and_a_squad_is_needed(client, db, catalogue) -> None:
    who, _, _ = squad_of(db, catalogue)
    first = ok(client.post("/season/start", headers=who))
    assert first["squad"]["empty"] == 8
    assert client.post("/season/game", headers=who).status_code == 409
    client.post("/squad/auto", headers=who)
    again = ok(client.post("/season/start", headers=who))
    assert again["season"]["number"] == 1 and len(again["history"]) == 1
    assert again["season"]["next"]["game"] == 1 and again["season"]["next"]["opponent"]["slots"]


def test_R510_games_go_in_order_and_the_squad_is_fixed_at_kickoff(client, db, ready) -> None:
    who, pid, seen = ready
    started = ok(client.post("/season/game", headers=who))["season"]["next"]
    early = client.post("/season/play", headers=who, json={"season": 1, "game": 2})
    assert early.status_code == 409
    client.post("/squad", headers=who, json={"slots": {}})  # emptying the squad now changes nothing
    again = ok(client.post("/season/game", headers=who))["season"]["next"]
    assert again["opponent"] == started["opponent"] and again["lineup"] == started["lineup"]
    got = play(client, who)
    assert got["lineup"] == started["lineup"]
    assert got["overview"]["season"]["next"]["game"] == 2


def test_R510_opponents_differ_alternate_and_ramp(client, db, ready, monkeypatch) -> None:
    who, _, _ = ready
    always(monkeypatch, True)
    games = [play(client, who)["opponent"] for _ in range(6)]
    homes = [g["home"] for g in games]
    assert all(a != b for a, b in zip(homes, homes[1:], strict=False))
    assert len({g["name"] for g in games}) > 1


def test_R511_no_seed_reaches_the_browser(client, db, ready, monkeypatch) -> None:
    who, _, _ = ready
    close(monkeypatch)
    seen = [ok(client.get("/season", headers=who)), ok(client.post("/season/game", headers=who))]
    seen.append(ok(client.post("/season/question", headers=who)))
    seeds = [s for (s,) in db.execute(select(SeasonGame.seed))]
    seeds += [s for (s,) in db.execute(select(Season.seed))]
    assert len(seeds) >= 2
    assert not [s for s in seeds if s in dump(seen)]
    assert "seed" not in dump(seen) and "result" not in seen[1]["season"]["next"]
    seen.append(play(client, who))
    assert not [s for s in seeds if s in dump(seen)]


def test_R514_reload_mid_game_resumes_the_same_question(
    client, db, ready, later, monkeypatch
) -> None:
    who, _, _ = ready
    close(monkeypatch)
    assert client.post("/season/question", headers=who).status_code == 409  # not started
    client.post("/season/game", headers=who)
    a = ok(client.post("/season/question", headers=who))
    assert ok(client.post("/season/question", headers=who))["challenge_id"] == a["challenge_id"]
    held = ok(client.get("/season", headers=who))["season"]["next"]["clutch"]
    assert held["open"]["challenge_id"] == a["challenge_id"] and held["asked"]


def test_R513_a_game_pays_once_and_only_to_its_owner(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    always(monkeypatch, True)
    client.post("/season/game", headers=who)
    body = {"season": 1, "game": 1, "won": True, "coins": 9999, "seed": "x"}
    other = {"x-player": str(uuid.uuid4())}
    assert client.post("/season/play", headers=other, json=body).status_code == 409
    assert ledger_sum(db, pid) == 0  # nothing before the game is played
    first = ok(client.post("/season/play", headers=who, json=body))
    assert first["result"]["rewards"]["coins"] == t.SEASON_WIN[0] == ledger_sum(db, pid)
    xp = db.get_one(PlayerProgress, pid).state["xp"]
    again = ok(client.post("/season/play", headers=who, json=body | {"clutch": True}))
    assert again["result"] == first["result"]
    assert ledger_sum(db, pid) == t.SEASON_WIN[0]
    assert db.get_one(PlayerProgress, pid).state["xp"] == xp


def test_R513_daily_caps_hold_and_are_shown(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    always(monkeypatch, True)
    monkeypatch.setitem(t.REWARD_CAPS, "season", (40, 0, 1))
    paid = [play(client, who)["result"]["rewards"] for _ in range(3)]
    assert [p["coins"] for p in paid] == [20, 20, 20]  # R601: no coin cap
    assert [p["capped"] for p in paid] == [False, True, True]
    assert [p["xp"] for p in paid] == [30, 10, 0]
    caps = ok(client.get("/season", headers=who))["caps"]
    assert "coins" not in caps and caps["xp"] == {"cap": 40, "left": 0}
    assert ledger_sum(db, pid) == 60


def test_R512_a_champion_season_pays_a_pack_a_trophy_and_an_item(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    always(monkeypatch, True)
    games = [play(client, who) for _ in range(21)]
    assert [g["round"] for g in games[17:]] == list(t.PLAYOFF_NAMES)
    assert games[-1]["champion"] and games[-1]["season_over"]
    assert "Champion" in games[-1]["result"]["rewards"]["notes"]
    state = db.get_one(PlayerProgress, pid).state
    assert "champion" in state["achievements"]
    (key,) = [k for k in state["waiting"] if k.startswith("prize-") and "level" not in k]
    pack = ok(client.post(f"/packs/open/{key}", headers=who))
    assert len(pack["cards"]) == t.PACKS["premium"]["size"]
    view = ok(client.get("/season", headers=who))
    assert view["season"] is None
    assert view["history"] == [
        {"number": 1, "status": "finished", "wins": 17, "losses": 0, "champion": True}
    ]
    assert ok(client.post("/season/start", headers=who))["season"]["number"] == 2


def test_R512_missing_the_playoffs_still_finishes_with_participation(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    always(monkeypatch, False)
    games = [play(client, who) for _ in range(17)]
    assert games[-1]["season_over"] and not games[-1]["champion"]
    assert games[-1]["result"]["rewards"]["xp"] == t.SEASON_PLAYED[1]
    table = games[-1]["overview"]["history"]
    assert table[0]["losses"] == 17 and table[0]["status"] == "finished"
    assert client.post("/season/game", headers=who).status_code == 409


def test_R512_the_league_table_is_deterministic_and_holds_the_player(client, db, ready) -> None:
    who, _, _ = ready
    play(client, who)
    a = ok(client.get("/season", headers=who))["season"]["standings"]
    assert a == ok(client.get("/season", headers=who))["season"]["standings"]
    assert sum(x["you"] for x in a) == 1
    assert [x["rank"] for x in a] == list(range(1, len(a) + 1))
    assert all(x["wins"] + x["losses"] == 1 for x in a)


def test_R514_abandoning_keeps_what_was_paid(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    always(monkeypatch, True)
    play(client, who)
    client.post("/season/game", headers=who)
    left = ok(client.post("/season/abandon", headers=who))
    assert left["season"] is None and left["history"][0]["status"] == "abandoned"
    assert ledger_sum(db, pid) == t.SEASON_WIN[0]
    body = {"season": 1, "game": 2}
    assert client.post("/season/play", headers=who, json=body).status_code == 409
    assert ok(client.post("/season/start", headers=who))["season"]["number"] == 2


def test_R514_a_season_moves_with_sign_up_and_goes_with_the_account(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    always(monkeypatch, True)
    play(client, who)
    web = player(client, "seasoner")
    ok(web.post("/progress/import", json={"player": str(pid)}))
    got = ok(web.get("/season"))
    assert got["season"]["wins"] == 1
    from test_leaderboard import PASSWORD

    r = web.post("/account/delete", json={"password": PASSWORD})
    assert r.status_code == 204, r.text
    assert not db.scalars(select(Season)).all()


def test_R513_upgrading_after_kickoff_does_not_change_the_game(client, db, ready) -> None:
    who, pid, seen = ready
    before = ok(client.post("/season/game", headers=who))["season"]["next"]["power"]
    db.get_one(CardInventory, (pid, seen["QB"].card_id)).level = 3
    db.commit()
    assert play(client, who)["result"]["power"] == before


@pytest.mark.parametrize("off", ["season", "packs", "ultimate", "squad"])
def test_R510_off_by_flag(client, monkeypatch, off) -> None:
    from app.config import FEATURES, settings

    monkeypatch.setattr(settings, "features", ",".join(f for f in FEATURES if f != off))
    assert client.get("/season", headers={"x-player": str(uuid.uuid4())}).status_code == 404


def test_R514_sign_up_keeps_training_squad_upgrades_and_todays_caps(
    client, db, ready, monkeypatch
) -> None:
    who, pid, seen = ready
    always(monkeypatch, True)
    for _ in range(17):
        play(client, who)
    db.get_one(CardInventory, (pid, seen["QB"].card_id)).level = 2
    db.commit()
    before = db.get_one(PlayerProgress, pid).state
    assert before["training"] > 0
    web = player(client, "keeper")
    ok(web.post("/progress/import", json={"player": str(pid)}))
    db.expire_all()
    mine = db.scalars(select(PlayerProgress).where(PlayerProgress.account_id.is_not(None))).one()
    assert mine.state["training"] == before["training"]
    assert mine.state["squad"] == before["squad"]
    assert mine.state["paid"] == before["paid"]
    assert db.get_one(CardInventory, (mine.id, seen["QB"].card_id)).level == 2


def test_R514_abandoning_an_unplayed_season_leaves_no_row(client, db, ready) -> None:
    who, _, _ = ready
    ok(client.post("/season/abandon", headers=who))
    assert not db.scalars(select(Season)).all()
    huge = {"season": 10**12, "game": 1}
    assert client.post("/season/play", headers=who, json=huge).status_code == 422


def test_R515_reading_creates_no_player(client, db) -> None:
    before = len(db.scalars(select(PlayerProgress)).all())
    got = ok(client.get("/season", headers={"x-player": str(uuid.uuid4())}))
    assert got["season"] is None and got["history"] == []
    assert len(db.scalars(select(PlayerProgress)).all()) == before


def test_R516_the_champion_item_unlocks_only_for_a_champion(client, db, ready, monkeypatch) -> None:
    who, _, _ = ready
    last = avatar.PARTS["accessory"] - 1
    assert ok(client.get("/avatar", headers=who))["locks"]["accessory"][last] is None
    always(monkeypatch, True)
    for _ in range(21):
        play(client, who)
    assert ok(client.get("/avatar", headers=who))["locks"]["accessory"][last] == 0


def test_R530_winning_with_an_upgraded_card_and_a_season_earn_achievements(
    client, db, ready, monkeypatch
) -> None:
    who, pid, seen = ready
    db.get_one(CardInventory, (pid, seen["QB"].card_id)).level = 1
    db.commit()
    always(monkeypatch, True)
    for _ in range(21):
        play(client, who)
    have = db.get_one(PlayerProgress, pid).state["achievements"]
    assert {"champion", "upgraded_win"} <= set(have)


def test_R600_an_open_question_follows_the_sign_up(client, db, ready, monkeypatch) -> None:
    who, pid, _ = ready
    close(monkeypatch)
    ok(client.post("/season/game", headers=who))
    cid = ok(client.post("/season/question", headers=who))["challenge_id"]
    web = player(client, "midgame")
    ok(web.post("/progress/import", json={"player": str(pid)}))
    ok(web.post("/game/reveal", json={"challenge_id": cid}))  # any kind of question: still theirs


def sim(client, who, game: int, season: int = 1):
    return client.post("/season/sim", headers=who, json={"season": season, "game": game})


def test_R682_sim_stops_at_the_playoffs_and_a_repeat_is_refused(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    always(monkeypatch, True)
    got = ok(sim(client, who, 1))
    assert got["played"] == t.SEASON_GAMES
    assert got["overview"]["season"]["next"]["game"] == t.SEASON_GAMES + 1
    paid = ledger_sum(db, pid)
    assert paid > 0
    assert sim(client, who, 1).status_code == 409  # a double click
    assert ledger_sum(db, pid) == paid
    rest = ok(sim(client, who, t.SEASON_GAMES + 1))
    assert rest["played"] == 4 and rest["overview"]["history"][0]["champion"]


def test_R684_the_champion_path_pays_once_and_xp_at_the_cap_pays_zero(
    client, db, ready, monkeypatch
) -> None:
    who, pid, _ = ready
    always(monkeypatch, True)
    monkeypatch.setitem(t.REWARD_CAPS, "season", (0, 1000, 1))
    for n in (1, t.SEASON_GAMES + 1):
        ok(sim(client, who, n))
    state = db.get_one(PlayerProgress, pid).state
    assert state["xp"] == 0 and "champion" in state["achievements"]
    paid = ledger_sum(db, pid)
    last = {"season": 1, "game": 21}
    again = ok(client.post("/season/play", headers=who, json=last))
    assert again["result"]["rewards"]["xp"] == 0 and ledger_sum(db, pid) == paid
    assert sim(client, who, 22).status_code == 409


def test_R851_a_finished_season_is_recapped_with_what_it_paid(
    client, db, ready, monkeypatch
) -> None:
    who, _, _ = ready
    assert "recap" not in ok(client.get("/season", headers=who))  # nothing to recap mid-season
    always(monkeypatch, False)
    games = [play(client, who) for _ in range(17)]
    recap = ok(client.get("/season", headers=who))["recap"]
    assert (recap["wins"], recap["losses"], recap["champion"]) == (0, 17, False)
    for kind in ("coins", "xp", "training"):
        assert recap["rewards"][kind] == sum(g["result"]["rewards"][kind] for g in games)
    assert len(recap["standouts"]) <= 3  # only cards that beat their match-ups
    assert all(s["margin"] > 0 for s in recap["standouts"])


def test_R956_a_stronger_squad_wins_more_often_but_not_always() -> None:
    chances = [match.chance(mine, 80.0, t.GAME_CURVE) for mine in (70.0, 80.0, 90.0, 200.0)]
    assert chances == sorted(chances) and 0 < chances[0] < chances[1] < chances[2]
    assert chances[-1] < 1


def test_R957_a_refresh_cannot_reroll_a_clutch_question(client, db, ready, monkeypatch) -> None:
    who, _, _ = ready
    close(monkeypatch)
    ok(client.post("/season/game", headers=who))
    first = ok(client.post("/season/question", headers=who))["challenge_id"]
    assert ok(client.post("/season/question", headers=who))["challenge_id"] == first
