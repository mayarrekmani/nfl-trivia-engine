"""R8-R10, R16, R21, R22, R27, R29: the reveal against an independent recomputation."""

import random
import statistics
from decimal import Decimal

import pytest
from factories import CUTOFF, LATEST
from fastapi.testclient import TestClient
from helpers import DIFFICULTIES, MIN_ANSWERS, STAT_MODES, reveal
from oracle import STAT_COLUMNS, League, groups_for, tid

BANDS = {"easy": (25, 50), "medium": (50, 75), "hard": (75, 90), "expert": (90, 99)}


@pytest.mark.parametrize("difficulty", DIFFICULTIES)
@pytest.mark.parametrize("mode", STAT_MODES)
def test_R10_R21_R22_R27_R29_reveal_matches_independent_oracle(
    client: TestClient, league: League, mode: str, difficulty: str
) -> None:
    rng = random.Random(f"{mode}{difficulty}")
    made, pcts = 0, []
    for _ in range(80):  # the server draws are unseeded: fewer makes the median below flaky
        req: dict = {
            "mode": mode, "difficulty": difficulty, "round_type": "unlimited",
            "include_postseason": rng.random() < 0.5,
            "randomize_team": rng.random() < 0.85,
        }  # fmt: skip
        if rng.random() < 0.6:
            req["season_range"] = [
                rng.randint(1999, 2016),
                rng.choice([2018, 2021, CUTOFF, LATEST]),
            ]
        r = client.post("/game/generate", json=req)
        if r.status_code == 409:
            assert "no_valid_combination" in r.json()["detail"]
            continue
        assert r.status_code == 201, r.text
        ch = r.json()
        made += 1
        lo, hi = ch["season_range"]
        assert ch["season_range"] == req.get("season_range", [1999, CUTOFF])
        assert ch["season_cutoff"] == hi
        assert ch["include_postseason"] is req["include_postseason"]
        assert ch["difficulty"] == difficulty and ch["mode"] == mode
        assert (ch["team"] is None) == (not req["randomize_team"])
        assert ch["stat_category"] in STAT_COLUMNS
        if ch["position"]:
            assert ch["position"] in groups_for(ch["stat_category"])
        if ch["scope"] == "season":
            assert lo <= ch["season"] <= hi

        want = league.eligible(ch)
        assert ch["eligible_count"] == len(want)
        assert len(want) >= MIN_ANSWERS[mode][difficulty]
        rev = reveal(client, ch["challenge_id"])
        assert rev["eligible_count"] == len(want)
        got = {e["player_id"]: Decimal(str(e["value"])) for e in rev["eligible"]}
        assert len(rev["eligible"]) == min(25, len(want)) == len(got)
        assert all(want[p] == v for p, v in got.items())
        assert sorted(got.values(), reverse=True) == sorted(want.values(), reverse=True)[:25]

        ref = ch["reference_player"]
        if mode == "random_generator":
            assert ch["scope"] == "season" and ref["value"] == ch["threshold"]
            match = [
                p
                for p in league.by_name[ref["name"]]
                if league.players[p]["position_group"] == ch["position"]
                and league.value(
                    p, ch["stat_category"], lo, hi, ch["include_postseason"], ch["season"]
                )
                == Decimal(str(ref["value"]))
                and (
                    not ch["team"]
                    or league.played_for(p, tid(ch["team"]), lo, hi, ch["include_postseason"])
                )
            ]
            assert match, "reference player does not satisfy the wheels"
        assert ch["threshold"] > 0
        pcts.append(league.percentile(ch))
    assert made >= 58, "too many 409s for settings that always have a valid combination"
    lo_b, hi_b = BANDS[difficulty]
    assert lo_b - 12 <= statistics.median(pcts) <= hi_b + 12, pcts


def test_R3_R10_namesake_tied_with_the_reference_player_still_counts(
    client: TestClient, league: League
) -> None:
    """Two players share a name and a value; only the reference player's ID is excluded."""
    ref, twin, season = next(
        (a, b, s)
        for ids in league.by_name.values()
        for a in ids
        for b in ids
        for s in range(1999, CUTOFF + 1)
        if a != b
        and league.players[a]["position_group"] == league.players[b]["position_group"]
        and league.players[a]["position_group"] in groups_for("receiving_tds")
        and league.value(a, "receiving_tds", s, s, False) > 0
        and league.value(a, "receiving_tds", s, s, False)
        == league.value(b, "receiving_tds", s, s, False)
    )
    keep = {"player": ref, "season": season, "category": "receiving_tds"}
    r = client.post(
        "/game/generate",
        json={
            "mode": "random_generator", "difficulty": "random", "randomize_team": False,
            "keep": keep,
        },
    )  # fmt: skip
    assert r.status_code == 201, r.text
    ch = r.json()
    assert ch["reference_player"]["player_id"] == ref
    want = league.eligible(ch)
    assert twin in want and ref not in want
    assert ch["eligible_count"] == len(want)
