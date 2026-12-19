"""Regression tests for bugs found in review: R3, R6, R16, R27 and input hardening."""

import json
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from factories import FATHER_NAME
from fastapi.testclient import TestClient
from helpers import DIFFICULTIES, generate, post, validate
from oracle import League
from test_generate import reference_id

from app.main import app

BIG = "x" * 20000


def tolerant(client: TestClient) -> TestClient:
    """Same overrides, but a server crash comes back as a 500 instead of raising."""
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("mode", ["statistical_roulette", "random_generator"])
@pytest.mark.parametrize("season", [2022, 2012, 1999])
def test_R27_keep_season_outside_the_range_is_409(
    client: TestClient, mode: str, season: int
) -> None:
    r = tolerant(client).post(
        "/game/generate",
        json={"mode": mode, "season_range": [2016, 2019], "keep": {"season": season}},
    )
    assert r.status_code == 409, r.text
    assert "no_valid_combination" in r.json()["detail"]


def test_R34_parallel_next_leaves_exactly_one_open_round(
    committing_app: Callable[[], TestClient],
) -> None:
    c = committing_app()
    for _ in range(3):
        sid = post(c, "/game/session", mode="statistical_roulette", round_type="unlimited")[
            "session_id"
        ]

        def nxt(_: int, sid: str = sid) -> int:
            cl = TestClient(app, raise_server_exceptions=False)
            return cl.post("/game/next", json={"session_id": sid}).status_code

        with ThreadPoolExecutor(6) as ex:
            codes = list(ex.map(nxt, range(6)))
        assert 500 not in codes, codes
        hist = c.get(f"/game/session/{sid}").json()["history"]
        assert [h["status"] for h in hist].count("open") == 1, hist


def test_R35_next_racing_validate_never_500s(
    committing_app: Callable[[], TestClient], league: League
) -> None:
    c = committing_app()
    started = time.monotonic()
    for _ in range(4):
        sid = post(c, "/game/session", mode="statistical_roulette", difficulty="easy",
                   round_type="unlimited")["session_id"]  # fmt: skip
        ch = post(c, "/game/next", session_id=sid)
        pids = list(league.eligible(ch))[:3]

        def hit(i: int, sid: str = sid, ch: dict = ch, pids: list = pids) -> int:
            cl = TestClient(app, raise_server_exceptions=False)
            if i % 2:
                return cl.post("/game/next", json={"session_id": sid}).status_code
            body = {"challenge_id": ch["challenge_id"], "player_id": pids[i // 2 % 3]}
            return cl.post("/game/validate", json=body).status_code

        with ThreadPoolExecutor(6) as ex:
            codes = list(ex.map(hit, range(6)))
        assert 500 not in codes and set(codes) <= {200, 201, 409}, codes
    assert time.monotonic() - started < 10


def test_R3_suffix_answer_does_not_match_the_father(client: TestClient, league: League) -> None:
    father = league.by_name[FATHER_NAME][0]
    son = league.by_name[FATHER_NAME + " Jr."][0]
    for _ in range(80):
        ch = generate(
            client, mode="statistical_roulette", difficulty="easy", round_type="unlimited",
            randomize_team=False,
        )  # fmt: skip
        ok = league.eligible(ch)
        if father in ok and son not in ok:
            res = validate(client, ch["challenge_id"], answer=FATHER_NAME + " Jr.")
            assert res["result"] == "incorrect" and res["player"]["player_id"] == son
            # a suffix nobody carries falls back to the plain name
            res = validate(client, ch["challenge_id"], answer=FATHER_NAME + " III")
            assert res["result"] == "correct" and res["player"]["player_id"] == father
            return
    pytest.fail("no challenge with the father eligible and the son not")


def test_R3_plain_name_does_not_match_the_son(client: TestClient, league: League) -> None:
    father = league.by_name[FATHER_NAME][0]
    for _ in range(80):
        ch = generate(
            client, mode="statistical_roulette", difficulty="easy", round_type="unlimited",
            randomize_team=False,
        )  # fmt: skip
        if father not in league.eligible(ch):
            res = validate(client, ch["challenge_id"], answer=FATHER_NAME)
            assert res["result"] == "incorrect" and res["player"]["player_id"] == father
            return
    pytest.fail("the father was always eligible")


BAD_KEEPS = [
    {"team": 5}, {"season": "soon"}, {"season": [2018]}, {"bogus": 1}, {"player": 7},
    {"position": ["QB"]}, {"category": {"a": 1}}, {"difficulty": 3}, {"team": None, "x": None},
]  # fmt: skip


@pytest.mark.parametrize("keep", [*BAD_KEEPS, "QB", ["team"], 5])
@pytest.mark.parametrize("mode", ["statistical_roulette", "random_generator"])
def test_R34_malformed_keep_is_422_never_500(client: TestClient, mode: str, keep: object) -> None:
    r = tolerant(client).post("/game/generate", json={"mode": mode, "keep": keep})
    assert r.status_code == 422, r.text
    assert "detail" in r.json()


@pytest.mark.parametrize("bad", ["a\u0000b", "\ud800", "ok\ud83d", BIG])
def test_R35_bad_answer_text_is_422_never_500(client: TestClient, bad: str) -> None:
    c = tolerant(client)
    ch = generate(client, mode="statistical_roulette", round_type="unlimited")
    for body in (
        {"challenge_id": ch["challenge_id"], "answer": bad},
        {"challenge_id": ch["challenge_id"], "player_id": bad},
    ):
        raw = json.dumps(body).encode()  # ascii-escaped, so a lone surrogate survives the wire
        r = c.post("/game/validate", content=raw, headers={"content-type": "application/json"})
        assert r.status_code == 422, (body.keys(), r.status_code, r.text[:200])


@pytest.mark.parametrize("bad", ["a%00b", BIG])
def test_R31_bad_search_text_is_422_never_500(client: TestClient, bad: str) -> None:
    r = tolerant(client).get(f"/players/search?q={bad}")
    assert r.status_code == 422, r.text[:200]


@pytest.mark.parametrize("path", ["/players/%00", "/players/a%00b", "/players/" + "9" * 5000])
def test_R31_bad_player_path_is_404_or_422_never_500(client: TestClient, path: str) -> None:
    assert tolerant(client).get(path).status_code in (404, 422)


def far_tier(tier: str) -> str:
    return {"easy": "expert", "medium": "expert", "hard": "easy", "expert": "easy"}[tier]


def test_R16_kept_player_outside_the_tier_band_is_409(client: TestClient, league: League) -> None:
    first = generate(client, mode="random_generator")
    pid = reference_id(league, first)
    keep = {"player": pid, "category": first["stat_category"], "season": first["season"]}
    r = client.post(
        "/game/generate",
        json={
            "mode": "random_generator",
            "difficulty": "easy",
            "keep": keep | {"difficulty": far_tier(first["difficulty"])},
        },
    )
    assert r.status_code == 409 and "no_valid_combination" in r.json()["detail"]


def test_R16_kept_player_with_random_difficulty_gets_a_tier_it_fits(
    client: TestClient, league: League
) -> None:
    first = generate(client, mode="random_generator")
    pid = reference_id(league, first)
    keep = {"player": pid, "category": first["stat_category"], "season": first["season"]}
    ch = generate(client, mode="random_generator", difficulty="random", keep=keep)
    assert ch["difficulty"] == first["difficulty"]
    assert Decimal(str(ch["reference_player"]["value"])) == Decimal(
        str(first["reference_player"]["value"])
    )


@pytest.mark.parametrize(
    "keep",
    [
        {"team": "NOPE"}, {"position": "XX"}, {"category": "not_a_stat"},
        {"player": "00-9999999"}, {"season": 1850}, {"difficulty": "nightmare"},
    ],
)  # fmt: skip
def test_R16_unknown_keep_values_are_409_quickly(
    client: TestClient, keep: dict[str, object]
) -> None:
    started = time.monotonic()
    r = tolerant(client).post("/game/generate", json={"mode": "random_generator", "keep": keep})
    assert r.status_code == 409, r.text
    assert "no_valid_combination" in r.json()["detail"]
    assert time.monotonic() - started < 3


@pytest.mark.parametrize("status", ["any", "active", "retired"])
@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_R6_identification_never_serves_a_player_without_a_headshot(
    client: TestClient, league: League, difficulty: str, status: str
) -> None:
    for _ in range(6):
        r = client.post(
            "/game/generate",
            json={
                "mode": "player_identification",
                "difficulty": difficulty,
                "player_status": status,
            },
        )
        if r.status_code == 409:  # a thin pool may be empty, but never a headshotless player
            assert "no_valid_combination" in r.json()["detail"]
            continue
        assert r.status_code == 201
        ch = r.json()
        assert (
            ch["headshot_url"] and league.players[league.head[ch["headshot_url"]]]["headshot_url"]
        )
