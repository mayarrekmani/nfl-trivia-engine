"""R500, R502-R504: the server's match model, checked against the curve in docs/game-design.md."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.engine import match
from app.engine import tuning as t
from app.nfl import matchup, positions
from app.nfl.dreamteam import SLOTS

CARDS = [
    SimpleNamespace(**c)
    for c in json.loads(
        (Path(__file__).resolve().parents[2] / "catalogue" / "cards.json").read_text("utf-8")
    )
]
TEAMS = [f"Team {n}" for n in range(32)]


def squad(rating: float) -> dict[str, float]:
    return dict.fromkeys(t.SQUAD_WEIGHTS, rating)


def test_R500_team_power_is_the_weighted_sum_and_empty_slots_are_zero() -> None:
    assert match.power(squad(90), t.SQUAD_WEIGHTS) == pytest.approx(90)
    one = {"QB": 90}
    assert match.power(one, t.SQUAD_WEIGHTS) == pytest.approx(90 * t.SQUAD_WEIGHTS["QB"])


@pytest.mark.parametrize(
    ("mine", "theirs", "want"),
    [(80, 80, 0.5), (84, 76.0, 0.7), (99, 50, 0.9), (50, 99, 0.1), (0, 80, 0.1)],
)
def test_R503_the_game_curve(mine, theirs, want) -> None:
    p = match.chance(mine, theirs, t.GAME_CURVE)
    assert p == pytest.approx(want, abs=0.01)


def test_R503_a_seed_always_gives_the_same_game() -> None:
    mine, theirs = matchup.opponent(CARDS, 1, 85, TEAMS[0]), matchup.opponent(CARDS, 2, 80, "B")
    a = matchup.play("seed", mine["slots"], theirs["slots"])
    assert a == matchup.play("seed", mine["slots"], theirs["slots"])
    assert a != matchup.play("other", mine["slots"], theirs["slots"])


def test_R503_scores_are_possible_and_match_the_winner_and_the_recap() -> None:
    mine = matchup.opponent(CARDS, 1, 85, "A")["slots"]
    theirs = matchup.opponent(CARDS, 2, 85, "B")["slots"]
    for seed in range(400):
        g = matchup.play(str(seed), mine, theirs)
        us, them = g["score"]
        assert us >= 0 and them >= 0 and us != them
        assert g["won"] == (us > them)
        assert g["recap"][-1]["score"] == [us, them]
        assert [b["slot"] for b in g["breakdown"]] == list(t.SQUAD_WEIGHTS)


def test_R502_opponents_are_deterministic_named_and_complete() -> None:
    a = matchup.opponent(CARDS, 7, 84, "Chicago Bears")
    assert a == matchup.opponent(CARDS, 7, 84, "Chicago Bears")
    assert a["name"] == "Chicago Bears" and a["flavor"]
    ids = [c["card_id"] for c in a["slots"].values()]
    assert len(set(ids)) == len(SLOTS) == 8
    for slot, c in a["slots"].items():
        assert positions.group(c["position"]) in SLOTS[slot]
    banned = set(ids)
    b = matchup.opponent(CARDS, 7, 84, "Chicago Bears", banned)
    assert not banned & {c["card_id"] for c in b["slots"].values()}


def test_R502_every_target_is_hit_within_three_points_from_the_real_catalogue() -> None:
    low, high = t.TARGET_RANGE
    targets = [low, 74, 80, 85, 90, 93, high]
    for target in targets:
        for seed in range(60):
            got = matchup.opponent(CARDS, seed, target, "X")["power"]
            assert abs(got - target) <= 3, (target, seed, got)


def test_R502_targets_ramp_and_follow_the_difficulty() -> None:
    season = [matchup.season_target(g, "medium") for g in range(1, 22)]
    ladder = [matchup.stage_target(s, "medium") for s in range(1, 31)]
    assert season == sorted(season)
    assert ladder[9] > ladder[10] and ladder[8] < ladder[10]  # a boss, then on upward
    assert matchup.season_target(5, "easy") < season[4] < matchup.season_target(5, "hard")
