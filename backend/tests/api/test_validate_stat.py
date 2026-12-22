"""R3, R10-R13, R17-R19, R35: answering statistical rounds."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from factories import PAIR_NAME
from fastapi.testclient import TestClient
from helpers import Clock, generate, post, reveal, ts, validate
from oracle import League, groups_for, tid


def wrong_ids(league: League, ch: dict, n: int) -> list[str]:
    ok = league.eligible(ch)
    pool = [p for p in league.values(ch) if p not in ok]
    assert len(pool) >= n
    return pool[:n]


def name_of(league: League, pid: str) -> str:
    return league.players[pid]["display_name"]


def team_years(ch: dict) -> tuple[int, int]:  # R313
    return (ch["season"],) * 2 if ch["scope"] == "season" else tuple(ch["season_range"])


def test_R10_correct_answer_by_id_scores_and_explains(client: TestClient, league: League) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="medium", round_type="unlimited")
    pid = next(iter(league.eligible(ch)))
    res = validate(client, ch["challenge_id"], player_id=pid)
    assert res["result"] == "correct"
    assert res["points"] == 150  # 100 x 1.5, no streak, untimed
    assert res["player"]["player_id"] == pid
    assert Decimal(str(res["value"])) == league.eligible(ch)[pid]
    assert res["round_over"] is False and "reveal" not in res or res["reveal"] is None
    assert res["stats"]["score"] == 150 and res["stats"]["correct"] == 1


def test_R10_incorrect_reports_the_two_conditions(client: TestClient, league: League) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy")
    pid = wrong_ids(league, ch, 1)[0]
    res = validate(client, ch["challenge_id"], player_id=pid)
    assert res["result"] == "incorrect" and res["points"] == 0
    assert Decimal(str(res["value"])) == league.values(ch)[pid]
    lo, hi = team_years(ch)
    assert res["played_for_team"] == league.played_for(
        pid, tid(ch["team"]), lo, hi, ch["include_postseason"]
    )
    assert res["attempts_left"] == 2 and res["round_over"] is False


def test_R10_team_must_hold_for_the_answer(client: TestClient, league: League) -> None:
    """A big enough value without the team relationship is incorrect."""
    for _ in range(20):
        ch = generate(
            client, mode="statistical_roulette", difficulty="easy", round_type="unlimited"
        )
        lo, hi = team_years(ch)
        for pid, v in league.values(ch).items():
            if v >= Decimal(str(ch["threshold"])) and not league.played_for(
                pid, tid(ch["team"]), lo, hi, ch["include_postseason"]
            ):
                res = validate(client, ch["challenge_id"], player_id=pid)
                assert res["result"] == "incorrect" and res["played_for_team"] is False
                return
    pytest.fail("no strong player without the team found")


def test_R10_player_from_incompatible_position_is_incorrect(
    client: TestClient, league: League
) -> None:
    ch = generate(client, mode="statistical_roulette", round_type="unlimited")
    bad = next(
        p
        for p, v in league.players.items()
        if v["position_group"] not in groups_for(ch["stat_category"])
    )
    assert validate(client, ch["challenge_id"], player_id=bad)["result"] == "incorrect"


def test_R35_answer_by_name_resolves_through_aliases(client: TestClient, league: League) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy", round_type="unlimited")
    eligible = league.eligible(ch)
    pid = next(p for p in eligible if len(league.by_name[name_of(league, p)]) == 1)
    res = validate(client, ch["challenge_id"], answer=name_of(league, pid).upper())
    assert res["result"] == "correct" and res["player"]["player_id"] == pid


def test_R2_unknown_name_costs_no_attempt_and_scores_nothing(client: TestClient) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy")
    res = validate(client, ch["challenge_id"], answer="Zzyzx Notaplayer")
    assert res["result"] == "unknown_player" and res["points"] == 0
    assert res["attempts_left"] == ch["attempts_left"] == 3
    assert res["round_over"] is False and res["stats"]["attempts"] == 0
    assert "player" not in res or res["player"] is None


def test_R11_duplicate_scores_nothing_and_keeps_streak(client: TestClient, league: League) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy", round_type="unlimited")
    a, b = list(league.eligible(ch))[:2]
    assert validate(client, ch["challenge_id"], player_id=a)["points"] == 100
    dup = validate(client, ch["challenge_id"], player_id=a)
    assert dup["result"] == "duplicate" and dup["points"] == 0
    assert dup["stats"]["score"] == 100 and dup["stats"]["streak"] == 1
    assert validate(client, ch["challenge_id"], player_id=b)["points"] == 110  # streak intact


def test_R17_streak_grows_ten_percent_up_to_fifty(client: TestClient, league: League) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy", round_type="unlimited")
    pts = [
        validate(client, ch["challenge_id"], player_id=p)["points"]
        for p in list(league.eligible(ch))[:8]
    ]
    assert pts == [100, 110, 120, 130, 140, 150, 150, 150]


def test_R17_incorrect_resets_streak_and_best_streak_is_kept(
    client: TestClient, league: League
) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy", round_type="unlimited")
    ok = list(league.eligible(ch))
    validate(client, ch["challenge_id"], player_id=ok[0])
    validate(client, ch["challenge_id"], player_id=ok[1])
    res = validate(client, ch["challenge_id"], player_id=wrong_ids(league, ch, 1)[0])
    assert res["stats"]["streak"] == 0 and res["stats"]["best_streak"] == 2
    assert validate(client, ch["challenge_id"], player_id=ok[2])["points"] == 100


def test_R17_streak_survives_into_the_next_round(client: TestClient, league: League) -> None:
    sid = post(client, "/game/session", mode="statistical_roulette", difficulty="easy")[
        "session_id"
    ]
    ch = post(client, "/game/next", session_id=sid)
    assert (
        validate(client, ch["challenge_id"], player_id=next(iter(league.eligible(ch))))["points"]
        == 100
    )
    ch2 = post(client, "/game/next", session_id=sid)
    assert (
        validate(client, ch2["challenge_id"], player_id=next(iter(league.eligible(ch2))))["points"]
        == 110
    )


def test_R17_round_ended_without_a_correct_answer_resets_streak(
    client: TestClient, league: League
) -> None:
    sid = post(client, "/game/session", mode="statistical_roulette", difficulty="easy")[
        "session_id"
    ]
    ch = post(client, "/game/next", session_id=sid)
    validate(client, ch["challenge_id"], player_id=next(iter(league.eligible(ch))))
    ch2 = post(client, "/game/next", session_id=sid)
    reveal(client, ch2["challenge_id"])  # gave up
    assert client.get(f"/game/session/{sid}").json()["stats"]["streak"] == 0


@pytest.mark.parametrize(
    "difficulty,points", [("easy", 100), ("medium", 150), ("hard", 200), ("expert", 300)]
)
def test_R17_difficulty_multiplier(
    client: TestClient, league: League, difficulty: str, points: int
) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty=difficulty)
    res = validate(client, ch["challenge_id"], player_id=next(iter(league.eligible(ch))))
    assert res["points"] == points


def test_R12_single_round_ends_on_a_correct_answer_with_reveal(
    client: TestClient, league: League
) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy")
    assert ch["attempts_left"] == 3
    res = validate(client, ch["challenge_id"], player_id=next(iter(league.eligible(ch))))
    assert res["round_over"] is True
    assert res["reveal"]["eligible_count"] == ch["eligible_count"]
    assert len(res["reveal"]["accepted"]) == 1
    r = client.post("/game/validate", json={"challenge_id": ch["challenge_id"], "answer": "x"})
    assert r.status_code == 409 and "detail" in r.json()


def test_R12_single_round_ends_after_three_incorrect(client: TestClient, league: League) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy")
    left = []
    for pid in wrong_ids(league, ch, 3):
        res = validate(client, ch["challenge_id"], player_id=pid)
        left.append((res["attempts_left"], res["round_over"]))
    assert left == [(2, False), (1, False), (0, True)]
    assert res["reveal"]["eligible"]
    assert (
        client.post(
            "/game/validate", json={"challenge_id": ch["challenge_id"], "answer": "x"}
        ).status_code
        == 409
    )


def test_R12_unlimited_round_ends_only_on_reveal(client: TestClient, league: League) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy", round_type="unlimited")
    for pid in wrong_ids(league, ch, 5):
        assert validate(client, ch["challenge_id"], player_id=pid)["round_over"] is False
    for pid in list(league.eligible(ch))[:3]:
        assert validate(client, ch["challenge_id"], player_id=pid)["round_over"] is False
    rev = reveal(client, ch["challenge_id"])
    assert len(rev["accepted"]) == 3


def test_R13_reveal_is_idempotent_and_ends_the_round(client: TestClient, league: League) -> None:
    ch = generate(client, mode="statistical_roulette", difficulty="easy", round_type="unlimited")
    validate(client, ch["challenge_id"], player_id=next(iter(league.eligible(ch))))
    a, b = reveal(client, ch["challenge_id"]), reveal(client, ch["challenge_id"])
    assert a == b
    assert len(a["eligible"]) == min(25, a["eligible_count"])
    vals = [Decimal(str(e["value"])) for e in a["eligible"]]
    assert vals == sorted(vals, reverse=True)
    assert (
        client.post(
            "/game/validate", json={"challenge_id": ch["challenge_id"], "answer": "x"}
        ).status_code
        == 409
    )


def test_R3_shared_name_is_correct_for_each_eligible_holder_then_duplicate(
    client: TestClient, league: League
) -> None:
    pair = set(league.by_name[PAIR_NAME])
    assert len(pair) == 2
    for _ in range(60):
        ch = generate(
            client,
            mode="statistical_roulette",
            difficulty="easy",
            round_type="unlimited",
            randomize_team=False,
        )
        holders = pair & set(league.eligible(ch))
        if not holders:
            continue
        got = []
        for _ in range(len(holders)):
            res = validate(client, ch["challenge_id"], answer=PAIR_NAME.lower())
            assert res["result"] == "correct"
            got.append(res["player"]["player_id"])
        assert set(got) == holders
        assert validate(client, ch["challenge_id"], answer=PAIR_NAME)["result"] == "duplicate"
        return
    pytest.fail("no challenge where the shared name was eligible")


def test_R3_shared_name_with_no_eligible_holder_is_incorrect(
    client: TestClient, league: League
) -> None:
    pair = set(league.by_name[PAIR_NAME])
    for _ in range(80):
        ch = generate(
            client, mode="statistical_roulette", difficulty="expert", round_type="unlimited"
        )
        if not pair & set(league.eligible(ch)):
            assert validate(client, ch["challenge_id"], answer=PAIR_NAME)["result"] == "incorrect"
            return
    pytest.fail("the shared name was always eligible")


def timed(client: TestClient, clock: Clock, limit: int = 60) -> dict:
    return generate(
        client,
        mode="statistical_roulette",
        difficulty="medium",
        round_type="timed",
        time_limit_seconds=limit,
    )


def test_R12_timed_round_clocks(client: TestClient, clock: Clock) -> None:
    ch = timed(client, clock, 30)
    t0 = clock.t
    assert ts(ch["created_at"]) == ts(ch["server_now"]) == t0
    assert (ts(ch["starts_at"]) - t0).total_seconds() == 4
    assert (ts(ch["ends_at"]) - ts(ch["starts_at"])).total_seconds() == 30


def test_R12_late_answer_is_expired_but_one_second_grace_is_allowed(
    client: TestClient, clock: Clock, league: League
) -> None:
    ch = timed(client, clock)
    pid = next(iter(league.eligible(ch)))
    clock.set(ts(ch["ends_at"]))
    clock.advance(1.5)
    res = validate(client, ch["challenge_id"], player_id=pid)
    assert res["result"] == "expired" and res["points"] == 0 and res["stats"]["score"] == 0
    assert res["round_over"] is True and res["reveal"]["eligible_count"] == ch["eligible_count"]
    again = client.post(
        "/game/validate", json={"challenge_id": ch["challenge_id"], "player_id": pid}
    )
    assert again.status_code == 409
    ch2 = timed(client, clock)
    clock.set(ts(ch2["ends_at"]))
    clock.advance(0.5)
    assert (
        validate(client, ch2["challenge_id"], player_id=next(iter(league.eligible(ch2))))["result"]
        == "correct"
    )


def test_R12_expired_answer_never_counts_even_for_a_wrong_player(
    client: TestClient, clock: Clock, league: League
) -> None:
    ch = timed(client, clock)
    clock.set(ts(ch["ends_at"]))
    clock.advance(5)
    res = validate(client, ch["challenge_id"], answer="Zzyzx Notaplayer")
    assert res["result"] == "expired" and res["round_over"] is True
    assert reveal(client, ch["challenge_id"])["accepted"] == []


@pytest.mark.parametrize("elapsed,points", [(0, 225), (48, 165), (56, 150)])
def test_R18_timer_bonus_is_proportional_to_time_left(
    client: TestClient, clock: Clock, league: League, elapsed: int, points: int
) -> None:
    ch = timed(client, clock)  # medium, 60 s: x1.5, bonus up to +50%
    clock.set(ts(ch["starts_at"]))
    clock.advance(elapsed)
    if elapsed == 56:
        clock.set(ts(ch["ends_at"]))  # nothing left: no bonus
    res = validate(client, ch["challenge_id"], player_id=next(iter(league.eligible(ch))))
    assert res["points"] == points


def test_R11_R19_concurrent_duplicates_score_once(
    committing_app: Callable[[], TestClient], league: League
) -> None:
    c = committing_app()
    ch = generate(c, mode="statistical_roulette", difficulty="easy", round_type="unlimited")
    pid = next(iter(league.eligible(ch)))

    def hit(_: int) -> str:
        r = committing_app().post(
            "/game/validate", json={"challenge_id": ch["challenge_id"], "player_id": pid}
        )
        assert r.status_code == 200, r.text
        return r.json()["result"]

    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(hit, range(8)))
    assert results.count("correct") == 1 and results.count("duplicate") == 7
    stats = c.get(f"/game/session/{ch['session_id']}").json()["stats"]
    assert stats["score"] == 100 and stats["correct"] == 1
