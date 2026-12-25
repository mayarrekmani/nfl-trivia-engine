# ruff: noqa: F811
"""R904, R924: every value a browser could try to forge is ignored or refused."""

from sqlalchemy.orm import Session
from test_leaderboard import later, target  # noqa: F401
from test_packs import buy, catalogue, fund, ledger_sum  # noqa: F401
from test_progress import answered, claim, me

FORGED = {"xp": 999_999, "coins": 999_999, "score": 999_999, "points": 999_999, "won": True}


def test_R924_an_answer_cannot_carry_its_own_score(client, db: Session, later) -> None:
    ch = client.post("/game/generate", json={"mode": "player_identification"}).json()
    later()
    body = {"challenge_id": ch["challenge_id"], "player_id": target(db, ch["challenge_id"])}
    r = client.post("/game/validate", json=body | FORGED).json()
    assert 0 < r["points"] < 999_999 and r["stats"]["score"] == r["points"]
    assert client.post("/game/validate", json=body | FORGED).status_code == 409  # no replay


def test_R924_a_reward_claim_takes_only_the_round_id(client, db: Session, later) -> None:
    who = me()
    got = claim(client, answered(client, db, later), who, **FORGED)
    assert 0 < got["xp"] < 999_999 and got["coins"] < 999_999
    ch = client.post("/game/generate", json={"mode": "player_identification"}, headers=who).json()
    open_round = {"challenge_id": ch["challenge_id"]} | FORGED
    assert client.post("/progress/claim", json=open_round, headers=who).status_code == 409


def test_R933_a_purchase_cannot_set_its_price_or_cards(client, db: Session, catalogue) -> None:
    who = me()
    assert buy(client, who, **FORGED).status_code == 402
    pid = fund(db, who, 150)
    got = buy(client, who, price=0, card_ids=[catalogue[0].card_id], **FORGED).json()
    assert got["coins"] == ledger_sum(db, pid) == 50 and len(got["cards"]) == 3


def test_R904_cards_not_owned_cannot_be_fielded(client, catalogue) -> None:
    who, card = me(), catalogue[0].card_id
    for path, body in (
        ("/squad", {"slots": {"QB": card}}),
        ("/battles/hand", {"cards": [card] * 5}),
    ):
        assert client.post(path, json=body, headers=who).status_code in (404, 409, 422), path
    up = client.post(f"/ultimate/cards/{card}/upgrade", json={"to_level": 1}, headers=who)
    assert up.status_code == 404 and up.json()["detail"] == "you do not own that card"


def test_R904_goals_locked_parts_and_results_cannot_be_claimed(client) -> None:
    who = me()
    goals = client.get("/today", headers=who).json()["goals"]
    for g in goals:
        sent = client.post("/today/claim", json={"key": g["key"]}, headers=who)
        assert sent.status_code == 409, g["key"]
    assert (
        client.post("/today/claim", json={"key": "answers"} | FORGED, headers=who).status_code
        == 422
    )
    look = {"shape": 0, "helmet": 0, "mask": 0, "jersey": -1, "eyeblack": 0, "accessory": 0}
    locked = client.get("/avatar", headers=who).json()["locks"]
    part, levels = next((k, v) for k, v in locked.items() if any(v))
    look[part] = next(i for i, level in enumerate(levels) if level)
    worn = client.post("/avatar", json=look | {"number": "1", "nickname": ""}, headers=who)
    assert worn.status_code in (403, 409, 422)
    play = client.post("/season/play", json={"season": 1, "game": 1} | FORGED, headers=who)
    assert play.status_code in (404, 409, 422)
    share = client.post("/daily/share", json={"session_id": "00000000-0000-0000-0000-000000000000"})
    assert share.status_code in (404, 409, 422)


def test_R925_a_reload_gets_the_same_grid_and_draft_back_and_strangers_do_not(client) -> None:
    mine, other = me(), me()
    for start, state, body in (
        ("/grid/start", "/grid/state", {}),
        ("/dreamteam/spin/start", "/dreamteam/spin/state", {"pack": "team"}),
    ):
        dealt = client.post(start, json=body, headers=mine).json()
        ids = {"challenge_id": dealt["challenge_id"]}
        again = client.post(state, json=ids, headers=mine)
        assert again.status_code == 200 and again.json()["challenge_id"] == dealt["challenge_id"]
        assert client.post(state, json=ids, headers=other).status_code == 404


def test_R925_a_grid_closed_by_a_newer_one_still_reads_back(client) -> None:
    mine = me()
    first = client.post("/grid/start", json={}, headers=mine).json()
    again = {"session_id": first["session_id"]}
    assert client.post("/grid/start", json=again, headers=mine).status_code == 201
    ids = {"challenge_id": first["challenge_id"]}
    old = client.post("/grid/state", json=ids, headers=mine)
    assert old.status_code == 200 and old.json()["over"]
