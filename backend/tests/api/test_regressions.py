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


def _tid(ch: dict[str, object]) -> str | None:
    team = ch["team"]
    return team["team_id"] if isinstance(team, dict) else None  # type: ignore[return-value]


def test_R15_avoid_never_repeats_the_avoided_values(client: TestClient) -> None:
    first = generate(client, mode="random_generator")
    sid = first["session_id"]
    for _ in range(12):
        avoid = {
            "position": first["position"],
            "category": first["stat_category"],
            "season": first["season"],
            "team": _tid(first),
        }
        ch = generate(client, mode="random_generator", session_id=sid, avoid=avoid)
        assert ch["position"] != avoid["position"]
        assert ch["stat_category"] != avoid["category"]
        assert ch["season"] != avoid["season"]
        assert _tid(ch) != avoid["team"]
        first = ch


def test_R15_avoid_the_player_and_the_difficulty(client: TestClient, league: League) -> None:
    first = generate(client, mode="random_generator")
    for _ in range(8):
        ch = generate(
            client, mode="random_generator", difficulty="random",
            avoid={"player": reference_id(league, first), "difficulty": first["difficulty"]},
        )  # fmt: skip
        assert reference_id(league, ch) != reference_id(league, first)
        assert ch["difficulty"] != first["difficulty"]
        first = ch


def test_R15_avoid_with_keep_rerolls_one_wheel(client: TestClient) -> None:
    # a team-season where several positions can answer: a random one may allow only one
    keep = {"team": "HRB", "season": 2020}
    first = generate(client, mode="random_generator", keep=keep)
    for _ in range(8):
        ch = generate(
            client, mode="random_generator", keep=keep, avoid={"position": first["position"]}
        )
        assert (_tid(ch), ch["season"]) == (keep["team"], keep["season"])
        assert ch["position"] != first["position"]


def test_R15_avoid_in_roulette_skips_the_category(client: TestClient) -> None:
    first = generate(client, mode="statistical_roulette")
    for _ in range(10):
        ch = generate(
            client, mode="statistical_roulette", avoid={"category": first["stat_category"]}
        )
        assert ch["stat_category"] != first["stat_category"]


def test_R15_same_value_in_keep_and_avoid_is_422(client: TestClient) -> None:
    r = client.post(
        "/game/generate",
        json={"mode": "random_generator", "keep": {"team": "ALP"}, "avoid": {"team": "ALP"}},
    )
    assert r.status_code == 422


def test_R15_avoid_with_nothing_left_is_409_quickly_and_keeps_the_round_open(
    client: TestClient,
) -> None:
    started = time.monotonic()
    first = generate(client, mode="random_generator")
    only = first["season"]  # a one-season range whose only season is avoided: nothing fits
    r = client.post(
        "/game/generate",
        json={
            "mode": "random_generator",
            "session_id": first["session_id"],
            "season_range": [only, only],
            "avoid": {"season": only},
        },
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "no_valid_combination"
    r = client.post(
        "/game/generate",
        json={
            "mode": "random_generator",
            "session_id": first["session_id"],
            "keep": {"position": "QB", "category": "passing_yards"},
            "avoid": {"category": "passing_yards"},
        },
    )
    assert r.status_code == 422
    assert time.monotonic() - started < 3
    hist = client.get(f"/game/session/{first['session_id']}").json()["history"]
    assert [h["status"] for h in hist] == ["open"]


def test_R15_prompt_says_the_before_the_team_name(client: TestClient) -> None:
    for _ in range(10):
        ch = generate(client, mode="statistical_roulette")
        if ch["team"]:
            assert f"for the {ch['team']['name']}" in ch["prompt"]
            return
    pytest.fail("no challenge with a team")


def test_R23_narrow_keep_still_works_when_the_only_candidate_is_recent(
    client: TestClient, league: League
) -> None:
    first = generate(client, mode="random_generator")
    team = first["team"]["team_id"] if first["team"] else None
    keep = {
        "player": reference_id(league, first),
        "category": first["stat_category"],
        "season": first["season"],
    } | ({"team": team} if team else {})
    ch = generate(client, mode="random_generator", session_id=first["session_id"], keep=keep)
    assert ch["reference_player"]["player_id"] == keep["player"]


def test_R16_search_time_limit_is_one_budget_for_all_tiers(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.nfl.eligibility as el
    import app.nfl.generation as gen

    def slow(*_a: object, **_k: object) -> list[object]:
        time.sleep(0.05)
        return []

    monkeypatch.setattr(el, "distribution", slow)
    monkeypatch.setattr(gen, "SEARCH_SECONDS", 0.4)
    started = time.monotonic()
    r = client.post("/game/generate", json={"mode": "random_generator", "difficulty": "random"})
    assert r.status_code == 409
    assert time.monotonic() - started < 1.0  # four separate budgets would take 1.6 s


def test_R12_retrying_a_wrong_answer_costs_no_second_attempt(
    client: TestClient, league: League
) -> None:
    ch = generate(client, mode="statistical_roulette", round_type="single")
    ok = set(league.eligible(ch))
    wrong = next(p for p in league.players if p not in ok)
    first = validate(client, ch["challenge_id"], player_id=wrong)
    again = validate(client, ch["challenge_id"], player_id=wrong)
    assert first["result"] == again["result"] == "incorrect"
    assert again["attempts_left"] == first["attempts_left"] == 2
    assert again["stats"] == first["stats"] and again["points"] == 0


def test_R8_prompt_uses_the_singular_for_a_threshold_of_one(client: TestClient) -> None:
    for _ in range(40):
        ch = generate(
            client, mode="statistical_roulette", difficulty="easy", include_postseason=False,
            keep={"category": "def_interceptions"},  # about one draw in three has a threshold of 1
        )  # fmt: skip
        one = " at least 1 " in ch["prompt"]
        assert one == (ch["threshold"] == 1)
        if one:
            word = ch["prompt"].split(" at least 1 ")[1].split(" in the ")[0].split(" from ")[0]
            assert not word.endswith("s"), ch["prompt"]
            return
    raise AssertionError("no challenge with a threshold of one")
