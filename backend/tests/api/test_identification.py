"""R1-R3, R5, R7: player_identification."""

import statistics
import unicodedata
from collections.abc import Callable
from typing import Any

import pytest
from factories import CUTOFF
from fastapi.testclient import TestClient
from helpers import DIFFICULTIES, generate, post, reveal, validate
from oracle import League


def find_target(
    client: TestClient, league: League, pred: Callable[[dict[str, Any]], bool], tries: int = 120
) -> tuple[dict[str, Any], dict[str, Any]]:
    for _ in range(tries):
        ch = generate(client, mode="player_identification", difficulty="random")
        p = league.target(ch)
        if pred(p):
            return ch, p
    pytest.fail("no matching target drawn")


def ascii_fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def test_R1_challenge_has_a_headshot_and_nothing_identifying(
    client: TestClient, league: League
) -> None:
    ch = generate(client, mode="player_identification")
    p = league.target(ch)
    assert ch["headshot_url"] and ch["attempts_left"] == 3 and ch["round_type"] == "single"
    for k in (
        "stat_category",
        "threshold",
        "team",
        "position",
        "reference_player",
        "eligible_count",
    ):
        assert ch.get(k) is None
    text = str(ch)
    assert p["player_id"] not in text and p["display_name"] not in text
    assert p["player_id"] not in ch["headshot_url"] and p["last_name"] not in ch["headshot_url"]


def test_R6_players_without_a_headshot_are_never_drawn(client: TestClient, league: League) -> None:
    for _ in range(40):
        ch = generate(client, mode="player_identification", difficulty="random")
        assert league.target(ch)["headshot_url"]


@pytest.mark.parametrize("status", ["active", "retired"])
def test_R7_status_filter(client: TestClient, league: League, status: str) -> None:
    for _ in range(15):
        ch = generate(
            client, mode="player_identification", player_status=status, difficulty="random"
        )
        assert league.target(ch)["active"] is (status == "active")


def test_R7_any_status_draws_both(client: TestClient, league: League) -> None:
    seen = {
        league.target(generate(client, mode="player_identification", difficulty="random"))["active"]
        for _ in range(40)
    }
    assert seen == {True, False}


@pytest.mark.usefixtures("no_difficulty")
def test_R5_difficulty_changes_the_pool(client: TestClient, league: League) -> None:
    means = []
    for d in DIFFICULTIES:
        sample = [
            league.best_percentile(
                league.target(generate(client, mode="player_identification", difficulty=d))[
                    "player_id"
                ],
                CUTOFF,
            )
            for _ in range(20)
        ]
        means.append(statistics.mean(sample))
    assert means[0] > means[1] > means[2] > means[3], means
    assert means[0] >= 85 and means[3] <= 55


def test_R5_no_repeat_inside_the_window(client: TestClient, league: League) -> None:
    sid = post(client, "/game/session", mode="player_identification", difficulty="medium")[
        "session_id"
    ]
    ids = [
        league.target(post(client, "/game/next", session_id=sid))["player_id"] for _ in range(45)
    ]
    assert len(set(ids)) == 45


def test_R5_every_tier_returns_a_challenge(client: TestClient) -> None:
    for d in DIFFICULTIES:
        assert generate(client, mode="player_identification", difficulty=d)["difficulty"] == d


def test_R3_correct_by_id_ends_round_with_identity_reveal(
    client: TestClient, league: League
) -> None:
    ch = generate(client, mode="player_identification")
    p = league.target(ch)
    res = validate(client, ch["challenge_id"], player_id=p["player_id"])
    assert res["result"] == "correct" and res["round_over"] is True and res["points"] > 0
    assert p["player_id"] in str(res["reveal"]) and p["display_name"] in str(res["reveal"])
    assert reveal(client, ch["challenge_id"]) == res["reveal"]


def test_R4_three_wrong_players_end_the_round_and_reveal(
    client: TestClient, league: League
) -> None:
    ch = generate(client, mode="player_identification")
    p = league.target(ch)
    others = [q for q in league.players if q != p["player_id"]][:3]
    outs = [validate(client, ch["challenge_id"], player_id=q) for q in others]
    assert [o["result"] for o in outs] == ["incorrect"] * 3
    assert [o["attempts_left"] for o in outs] == [2, 1, 0] and outs[-1]["round_over"]
    assert p["player_id"] in str(outs[-1]["reveal"])
    assert outs[0]["points"] == 0 and "reveal" not in outs[0] or outs[0]["reveal"] is None


def test_R4_give_up_reveals_the_player(client: TestClient, league: League) -> None:
    ch = generate(client, mode="player_identification")
    assert league.target(ch)["player_id"] in str(reveal(client, ch["challenge_id"]))


def test_R2_unknown_name_costs_nothing(client: TestClient) -> None:
    ch = generate(client, mode="player_identification")
    res = validate(client, ch["challenge_id"], answer="Qwx Nobody")
    assert res["result"] == "unknown_player" and res["attempts_left"] == 3


def test_R2_wrong_known_name_costs_an_attempt(client: TestClient, league: League) -> None:
    ch = generate(client, mode="player_identification")
    other = next(
        p
        for q, p in league.players.items()
        if q != league.target(ch)["player_id"] and len(league.by_name[p["display_name"]]) == 1
    )
    res = validate(client, ch["challenge_id"], answer=other["display_name"])
    assert res["result"] == "incorrect" and res["attempts_left"] == 2
    assert res["player"]["player_id"] == other["player_id"]


@pytest.mark.parametrize(
    "variant,pred",
    [
        ("lower", lambda p: True),
        ("upper", lambda p: True),
        ("punctuation", lambda p: True),
        ("accents", lambda p: ascii_fold(p["display_name"]) != p["display_name"]),
        ("suffix", lambda p: p["display_name"].split()[-1] in {"Jr.", "Sr.", "II", "III"}),
    ],
)
def test_R2_spelling_variants_are_accepted(
    client: TestClient, league: League, variant: str, pred: Callable[[dict[str, Any]], bool]
) -> None:
    ch, p = find_target(
        client, league, lambda p: pred(p) and len(league.by_name[p["display_name"]]) == 1
    )
    name = p["display_name"]
    text = {
        "lower": name.lower(),
        "upper": name.upper(),
        "punctuation": "  " + name.replace(" ", " - ").replace(".", "") + " ! ",
        "accents": ascii_fold(name),
        "suffix": name.rsplit(" ", 1)[0],
    }[variant]
    res = validate(client, ch["challenge_id"], answer=text)
    assert res["result"] == "correct" and res["player"]["player_id"] == p["player_id"]


def test_R2_R3_nickname_alias_resolves_to_the_id(client: TestClient, league: League) -> None:
    def nick(p: dict[str, Any]) -> bool:
        return any(a != p["display_name"] for a in league.aliases[p["player_id"]])

    ch, p = find_target(client, league, nick)
    alias = next(a for a in league.aliases[p["player_id"]] if a != p["display_name"])
    res = validate(client, ch["challenge_id"], answer=alias)
    assert res["result"] == "correct" and res["player"]["player_id"] == p["player_id"]
