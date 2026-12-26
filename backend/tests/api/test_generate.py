"""R8, R9, R14-R16, R20-R23, R27, R29, R34: generation rules."""

from decimal import Decimal

import pytest
from factories import CUTOFF, EMPTY_TEAM, LATE_NAME, LATEST, TEAMS
from fastapi.testclient import TestClient
from helpers import DIFFICULTIES, STAT_MODES, generate, post, reveal
from oracle import League, groups_for, tid

from app.nfl import generation

STAT = {"include_postseason": False}


@pytest.mark.parametrize("mode", STAT_MODES)
def test_R34_challenge_shape_and_no_answer_fields(client: TestClient, mode: str) -> None:
    ch = generate(client, mode=mode)
    for k in (
        "challenge_id session_id mode prompt rules_text difficulty round_type created_at "
        "starts_at ends_at server_now attempts_left stat_category scope threshold position "
        "reference_player eligible_count season_range season_cutoff include_postseason provenance"
    ).split():
        assert k in ch, k
    assert ch["mode"] == mode
    assert ch["difficulty"] in DIFFICULTIES
    assert ch["prompt"] and ch["rules_text"]
    assert ch["eligible_count"] >= 1  # R21
    assert ch["scope"] in ("career", "season")
    assert (ch["scope"] == "season") == (ch["season"] is not None)


def test_R20_R22_provenance_fields(client: TestClient) -> None:
    prov = generate(client, mode="statistical_roulette")["provenance"]
    assert set(prov) == {
        "source", "source_release", "source_updated_at", "imported_at", "season_cutoff",
        "season_type", "stat_category", "validation_version", "rules",
    }  # fmt: skip
    assert prov["season_type"] == "REG" and prov["season_cutoff"] == CUTOFF
    assert "test-release-1" in str(prov)


def test_R9_team_is_an_object_with_the_documented_keys(client: TestClient) -> None:
    team = generate(client, mode="statistical_roulette")["team"]
    assert set(team) == {"team_id", "name", "nickname", "color", "color2"}


def test_R9_randomize_team_false_has_no_team(client: TestClient) -> None:
    for _ in range(10):
        assert generate(client, mode="statistical_roulette", randomize_team=False)["team"] is None


def test_R9_randomize_team_true_picks_a_real_team(client: TestClient) -> None:
    teams = {
        tid(generate(client, mode="statistical_roulette", difficulty="expert")["team"])
        for _ in range(12)
    }
    assert teams <= set(TEAMS) and len(teams) >= 2 and EMPTY_TEAM not in teams


@pytest.mark.parametrize("post_on", [False, True])
def test_R29_rules_text_says_postseason_only_when_counted(
    client: TestClient, post_on: bool
) -> None:
    ch = generate(client, mode="statistical_roulette", include_postseason=post_on)
    assert ch["include_postseason"] is post_on
    assert ("postseason" in ch["rules_text"].lower()) is post_on
    assert ch["provenance"]["season_type"] == ("REG+POST" if post_on else "REG")


def test_R29_postseason_changes_the_totals(client: TestClient, league: League) -> None:
    """A career question over all seasons must differ when POST rows are added."""
    seen = set()
    for _ in range(25):
        for on in (False, True):
            ch = generate(
                client,
                mode="statistical_roulette",
                round_type="unlimited",
                season_range=[1999, CUTOFF],
                include_postseason=on,
                randomize_team=False,
                difficulty="easy",
            )
            if ch["scope"] == "career":
                seen.add(
                    (
                        on,
                        frozenset(league.eligible(ch))
                        == frozenset(league.eligible({**ch, "include_postseason": not on})),
                    )
                )
    assert any(not same for _, same in seen), "POST rows never altered any answer set"


def test_R27_default_cutoff_excludes_later_statistics(client: TestClient, league: League) -> None:
    late = league.by_name[LATE_NAME][0]
    for _ in range(25):
        ch = generate(
            client, mode="statistical_roulette", round_type="unlimited", difficulty="easy"
        )
        assert ch["season_range"] == [1999, CUTOFF] and ch["season_cutoff"] == CUTOFF
        if ch["scope"] == "season":
            assert ch["season"] <= CUTOFF
        rev = reveal(client, ch["challenge_id"])
        assert late not in {e["player_id"] for e in rev["eligible"]}


def test_R27_later_season_is_allowed_and_labelled_in_progress(
    client: TestClient, league: League
) -> None:
    late = league.by_name[LATE_NAME][0]
    hit = False
    for _ in range(40):
        ch = generate(
            client,
            mode="statistical_roulette",
            round_type="unlimited",
            difficulty="expert",
            randomize_team=False,
            season_range=[LATEST, LATEST],
        )
        assert ch["season_cutoff"] == LATEST
        assert "in progress" in (ch["rules_text"] + ch["prompt"]).lower()
        hit |= late in league.eligible(ch)
    assert hit  # the only season is the unfinished one, and the huge stat line counts there


def test_R15_season_range_is_honoured(client: TestClient, league: League) -> None:
    for _ in range(10):
        ch = generate(client, mode="random_generator", season_range=[2016, 2019])
        assert ch["season_range"] == [2016, 2019] and 2016 <= ch["season"] <= 2019


def test_R15_R14_keep_holds_wheels_and_rerolls_the_rest(client: TestClient) -> None:
    # a team and season with several valid challenges; a random one can have only one
    keep = {"team": "HRB", "season": 2020}
    first = generate(client, mode="random_generator", keep=keep)
    seen = set()
    for _ in range(12):
        ch = generate(client, mode="random_generator", session_id=first["session_id"], keep=keep)
        assert (tid(ch["team"]), ch["season"]) == (tid(first["team"]), first["season"])
        seen.add(
            (ch["stat_category"], ch["position"], ch["difficulty"], ch["reference_player"]["name"])
        )
    assert len(seen) > 1  # other wheels moved


@pytest.mark.parametrize("wheel", ["position", "category", "difficulty"])
def test_R15_every_wheel_can_be_kept(client: TestClient, wheel: str) -> None:
    first = generate(client, mode="random_generator")
    field = {"category": "stat_category"}.get(wheel, wheel)
    for _ in range(6):
        ch = generate(
            client,
            mode="random_generator",
            session_id=first["session_id"],
            keep={wheel: first[field]},
        )
        assert ch[field] == first[field]


def reference_id(league: League, ch: dict) -> str:
    name, val = ch["reference_player"]["name"], Decimal(str(ch["reference_player"]["value"]))
    lo, hi = ch["season_range"]
    return next(
        p
        for p in league.by_name[name]
        if league.value(p, ch["stat_category"], lo, hi, ch["include_postseason"], ch["season"])
        == val
    )


def test_R14_keep_player_keeps_the_reference(client: TestClient, league: League) -> None:
    first = generate(client, mode="random_generator")
    pid = reference_id(league, first)
    ch = generate(
        client, mode="random_generator", session_id=first["session_id"],
        keep={"player": pid, "season": first["season"]},
    )  # fmt: skip
    assert ch["reference_player"]["name"] == first["reference_player"]["name"]
    assert ch["season"] == first["season"]


def test_R16_keep_player_that_does_not_fit_is_409(client: TestClient, league: League) -> None:
    kicker = next(p for p, v in league.players.items() if v["position_group"] == "K")
    for keep in ({"player": kicker}, {"player": kicker, "season": 2018}):
        r = client.post("/game/generate", json={"mode": "random_generator", "keep": keep})
        assert r.status_code == 409 and "no_valid_combination" in r.json()["detail"]
    first = generate(client, mode="random_generator")
    other_pos = next(
        p for p, v in league.players.items()
        if v["position_group"] not in (first["position"], "K")
    )  # fmt: skip
    r = client.post(
        "/game/generate",
        json={
            "mode": "random_generator",
            "keep": {"player": other_pos, "position": first["position"]},
        },
    )
    assert r.status_code == 409


@pytest.mark.parametrize(
    "keep",
    [
        {"team": EMPTY_TEAM},  # nobody ever played for it
        {"position": "QB", "category": "receiving_yards"},  # incompatible
        {"season": 2001},  # no data that year
    ],
)
def test_R16_no_valid_combination_is_409(client: TestClient, keep: dict[str, object]) -> None:
    r = client.post("/game/generate", json={"mode": "random_generator", "keep": keep})
    assert r.status_code == 409
    assert "no_valid_combination" in r.json()["detail"]


def test_R16_generator_never_shows_incompatible_combinations(client: TestClient) -> None:
    for _ in range(30):
        ch = generate(client, mode="random_generator")
        assert ch["position"] in groups_for(ch["stat_category"])
        assert ch["eligible_count"] >= 1 and ch["reference_player"]["value"] > 0


def test_R23_no_repeat_of_stat_challenges(client: TestClient) -> None:
    sid = post(client, "/game/session", mode="statistical_roulette", difficulty="expert")[
        "session_id"
    ]
    keys = []
    for _ in range(20):
        ch = post(client, "/game/next", session_id=sid)
        keys.append(
            (ch["stat_category"], ch["scope"], ch["season"], ch["threshold"], tid(ch["team"]))
        )
    assert len(set(keys)) == 20


def test_R23_no_repeat_of_generator_challenges(client: TestClient) -> None:
    sid = post(client, "/game/session", mode="random_generator", difficulty="expert")["session_id"]
    keys = []
    for _ in range(20):
        ch = post(client, "/game/next", session_id=sid)
        keys.append(
            (ch["stat_category"], ch["season"], tid(ch["team"]), ch["reference_player"]["name"])
        )
    assert len(set(keys)) == 20


def test_R15_the_search_reaches_every_season(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = generate(client, mode="random_generator")["season"]  # a season that can be asked
    real = generation.el.distribution
    monkeypatch.setattr(generation, "RANDOM_TRIES", 0)  # only the systematic search
    monkeypatch.setattr(  # deterministic order with the target season tried last
        generation.random, "sample", lambda x, k: sorted(x, key=lambda v: v == target)[:k]
    )
    monkeypatch.setattr(
        generation.el, "distribution", lambda db, r: real(db, r) if r["season"] == target else []
    )
    assert generate(client, mode="random_generator")["season"] == target
