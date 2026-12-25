import pytest
from fastapi.testclient import TestClient
from helpers import dump
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_leaderboard import later, player  # noqa: F401
from test_progress import me

from app.config import settings
from app.db.models import Question, WalletEntry, XpAward
from app.engine import tuning
from app.nfl import endless
from app.nfl import grid as g


def step(web: TestClient, run: dict | None = None) -> dict:
    r = web.post("/endless/next", json={"session_id": run["session_id"]} if run else {})
    assert r.status_code == 200, r.text
    return r.json()


def state(web: TestClient, run: dict) -> dict:
    return web.post("/endless/state", json={"session_id": run["session_id"]}).json()


def right(db: Session, ch: dict) -> str:
    p = db.get_one(Question, ch["challenge_id"]).payload
    if "connection" in p:
        return p["connection"]
    if "target_player_id" in p:
        return p["target_player_id"]
    if "cell" in p:
        member = g.memberships(db, p["cell"]["cutoff"])
        return next(i for i, keys in member.items() if set(p["cell"]["keys"]) <= keys)
    from app.nfl import eligibility as el

    return el.eligible(db, p["rules"], limit=1)[0][0]


def answer(web: TestClient, run: dict, **body: str) -> dict:
    cid = run["challenge"]["challenge_id"]
    r = web.post("/game/validate", json={"challenge_id": cid, **body})
    assert r.status_code == 200, r.text
    return r.json()


def test_R113_three_misses_end_the_run(client: TestClient, db: Session) -> None:
    run = step(client)
    assert run["lives"] == 3 and run["step"] == 1
    for left in (2, 1, 0):
        out = answer(client, run, answer="Nobody Atall")
        if not out["round_over"]:  # an unknown name costs nothing; give up instead
            client.post("/game/reveal", json={"challenge_id": run["challenge"]["challenge_id"]})
        assert state(client, run)["lives"] == left
        run = step(client, run)
    assert run["challenge"] is None and run["lives"] == 0


def test_R113_skipping_a_step_costs_a_life(client: TestClient) -> None:
    run = step(client)
    assert step(client, run)["lives"] == 2


@pytest.mark.usefixtures("no_difficulty")
def test_R113_mixed_kinds_rising_difficulty_and_multiplier(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tuning, "ENDLESS_RAMP", ((0, "easy"), (4, "medium")))
    run = step(client)
    kinds, points = [], []
    for n in range(10):
        ch = run["challenge"]
        assert ch["attempts_left"] == 1 and '"player_id"' not in dump(ch)
        assert not kinds or ch["mode"] != kinds[-1]
        kinds.append(ch["mode"])
        how = "answer" if ch["mode"] == "connections" else "player_id"
        out = answer(client, run, **{how: right(db, ch)})
        assert out["result"] == "correct" and out["round_over"] and out["reveal"], (ch, out)
        points.append(out["points"] / tuning.DIFFICULTY[ch["difficulty"]])
        assert ch["difficulty"] == ("easy" if n < 4 else "medium")
        run = step(client, run)
    assert kinds[0] == "player_identification" and len(set(kinds)) >= 3
    assert points[1] > points[0] and run["correct"] == 10 and run["lives"] == 3


def test_R113_the_run_cannot_be_driven_from_other_modes(client: TestClient) -> None:
    run = step(client)
    body = {"session_id": run["session_id"]}
    assert client.post("/game/next", json=body).status_code == 422
    other = client.post("/game/generate", json={"mode": "player_identification"}).json()
    r = client.post("/endless/next", json={"session_id": other["session_id"]})
    assert r.status_code == 422


def test_R113_the_board_ranks_the_best_run(client: TestClient, db: Session, later) -> None:  # noqa: F811
    web = player(client, "Runner")
    best = 0
    for wins in (2, 1):
        run = step(web)
        for _ in range(wins):
            later()
            how = "answer" if run["challenge"]["mode"] == "connections" else "player_id"
            answer(web, run, **{how: right(db, run["challenge"])})
            run = step(web, run)
        best = max(best, run["score"])
    board = web.get("/boards?mode=endless&period=all").json()
    assert [(e["username"], e["score"]) for e in board["entries"]] == [("Runner", best)]
    # someone else's run cannot be continued
    body = {"session_id": run["session_id"]}
    assert client.post("/endless/next", json=body).status_code == 404


def test_R113_off_by_flag(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert client.post("/endless/next", json={}).status_code == 404


def test_R113_harder_steps_take_rarer_grid_squares() -> None:
    counts = [[90, 80, 70], [60, 50, 40], [30, 20, 10]]
    for _ in range(20):
        easy, expert = endless._square(counts, "easy"), endless._square(counts, "expert")
        assert counts[easy[0]][easy[1]] >= 70 and counts[expert[0]][expert[1]] <= 30


@pytest.mark.parametrize(("step_tier", "names"), [("easy", 4), ("medium", 0), ("hard", 0)])
def test_R302_only_an_easy_step_sends_choices(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, step_tier: str, names: int
) -> None:
    monkeypatch.setattr(endless, "tier", lambda *_: step_tier)
    ch = step(client)["challenge"]  # the first step is always a photo
    assert ch["difficulty"] == step_tier and len(ch.get("choices") or []) == names


def test_R910_state_hands_back_the_open_question_and_costs_no_life(client: TestClient) -> None:
    run = step(client)
    again = state(client, run)
    assert again["challenge"]["challenge_id"] == run["challenge"]["challenge_id"]
    assert (again["lives"], again["step"]) == (3, 1)
    client.post("/game/reveal", json={"challenge_id": run["challenge"]["challenge_id"]})
    assert state(client, run)["challenge"] is None


def test_R926_a_finished_run_lists_misses_and_totals_from_the_ledger(
    client: TestClient,
    db: Session,
    later,  # noqa: F811
) -> None:
    who = me()
    post = lambda path, body: client.post(path, json=body, headers=who)  # noqa: E731
    run = post("/endless/next", {}).json()
    sid, ids = run["session_id"], []
    while run["lives"]:
        ch = run["challenge"]
        ids.append(ch["challenge_id"])
        later()
        assert run["summary"] is None  # no answers while the run is live
        if len(ids) == 1:
            post("/game/validate", {"challenge_id": ids[0]} | _body(db, ch))
        else:
            post("/game/reveal", {"challenge_id": ch["challenge_id"]})
        post("/progress/claim", {"challenge_id": ch["challenge_id"]})
        run = post("/endless/next", {"session_id": sid}).json()
    got = run["summary"]
    assert (got["answered"], got["accuracy"], len(got["missed"])) == (4, 25, 3)
    assert all(m["prompt"] and m["answer"] for m in got["missed"])
    xp = sum(db.get_one(XpAward, i).xp for i in ids)
    bonus = sum(db.get_one(Question, i).payload.get("bonus_xp", 0) for i in ids)
    coins = db.scalar(
        select(func.sum(WalletEntry.amount)).where(
            WalletEntry.reason == "round", WalletEntry.ref.in_(ids)
        )
    )
    assert got["xp"] == xp + bonus > 0 and got["coins"] == (coins or 0)


def _body(db: Session, ch: dict) -> dict:
    a = right(db, ch)
    return {"answer": a} if ch["mode"] == "connections" else {"player_id": a}
