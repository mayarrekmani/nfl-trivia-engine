"""R640, R641: the five card stats in the committed catalogue."""

import json
from pathlib import Path

import pandas as pd
import pytest

from app.engine import tuning as t
from catalogue import rating, stats
from catalogue.build import career_team

CARDS = json.loads(
    (Path(__file__).resolve().parents[1] / "catalogue" / "cards.json").read_text(encoding="utf-8")
)


def best(name: str, stat: str) -> int:
    mine = [c["inputs"]["stats"][stat] for c in CARDS if c["display_name"] == name]
    assert mine, f"no card for {name}"
    return max(mine)


def test_R640_every_card_has_five_stats_and_the_model_version() -> None:
    for c in CARDS:
        five = c["inputs"]["stats"]
        assert sorted(five) == sorted(stats.NAMES)
        assert all(isinstance(v, int) and 0 <= v <= 100 for v in five.values()), c["card_id"]
        assert c["inputs"]["stats_model"] == t.STATS_VERSION


# Trent Williams, named in the brief, has no card: the data holds nothing to rate a lineman from
@pytest.mark.parametrize(
    ("name", "stat", "low"),
    [
        ("Derrick Henry", "str", 90),
        ("Aaron Donald", "str", 75),
        ("Aaron Donald", "def", 90),
        ("Tyreek Hill", "spd", 85),
        ("Jaylen Waddle", "spd", 80),
        ("Lamar Jackson", "spd", 95),
        ("Patrick Mahomes", "skl", 90),
        ("Justin Jefferson", "skl", 85),
        ("Travis Kelce", "skl", 90),
        ("Ray Lewis", "def", 90),
        ("Ed Reed", "def", 90),
        ("Deion Sanders", "spd", 80),
        ("Tom Brady", "clt", 95),
        ("Patrick Mahomes", "clt", 90),
        ("Jerry Rice", "clt", 65),  # only his playoffs from 1999 on are in the data
    ],
)
def test_R641_famous_players_land_where_they_should(name: str, stat: str, low: int) -> None:
    assert best(name, stat) >= low


@pytest.mark.parametrize(
    ("name", "stat", "high"),
    [("Tom Brady", "spd", 65), ("Derrick Henry", "def", 40), ("Tyreek Hill", "str", 70)],
)
def test_R641_weak_spots_stay_weak(name: str, stat: str, high: int) -> None:
    assert best(name, stat) <= high


def test_R641_clutch_still_tells_playoff_careers_apart() -> None:
    top = [c for c in CARDS if c["inputs"]["stats"]["clt"] == 100]
    assert len({c["player_id"] for c in top}) <= 12


def test_R640_missing_body_data_lands_in_the_middle() -> None:
    pool = pd.DataFrame(
        {"weight": [200.0, 220.0], "height": [70.0, 74.0], "rush_ypg": [1.0, 30.0]}
        | {c: [1.0, 2.0] for c in ("passing_yards", "passing_tds", "td_int", "pass_ypg")}
    )
    row = pool.iloc[0].copy()
    row["weight"] = row["height"] = float("nan")
    got = stats.stats("QB", row, pool, 0.0, pd.Series([0.0, 10.0]), 0.0)
    assert got["str"] == 70 and got["clt"] == 40


def test_R642_clutch_weighs_in_the_overall_rating() -> None:
    assert rating.with_clutch(90, 100) > rating.with_clutch(90, 70) > rating.with_clutch(90, 40)
    assert rating.with_clutch(t.RATING_BASE, 40) == t.RATING_BASE
    assert rating.with_clutch(99, 100) == 99


def test_R642_a_career_cards_team_does_not_depend_on_row_order() -> None:
    rows = pd.DataFrame(
        {"player_id": ["a"] * 4 + ["b"] * 2, "team": ["DEN", "IND", "DEN", "IND", "HOU", "ARI"],
         "games": [16, 16, 16, 16, 10, 3]}
    )  # fmt: skip
    for frame in (rows, rows.iloc[::-1]):
        assert career_team(frame).to_dict() == {"a": "DEN", "b": "HOU"}
