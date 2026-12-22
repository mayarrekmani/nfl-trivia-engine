import pytest

from app.nfl import positions
from app.nfl.dreamteam import DEFENSE, SLOTS


@pytest.mark.parametrize(
    "position",
    ["DE", "DT", "NT", "DL", "OLB", "ILB", "MLB", "LB", "CB", "S", "SAF", "FS", "SS", "DB"],
)
def test_R310_every_defensive_position_fits_the_defense_slot(position: str) -> None:
    assert positions.group(position) in SLOTS["DEF"] == DEFENSE


@pytest.mark.parametrize("position", ["C", "G", "OT", "K", "P", "LS", "PR", "", None, "XYZ"])
def test_R310_unknown_positions_fit_no_slot(position: str | None) -> None:
    assert positions.group(position) is None


def test_R310_offense_maps_to_its_slot() -> None:
    for p, g in (("QB", "QB"), ("FB", "RB"), ("RB", "RB"), ("WR", "WR"), ("TE", "TE")):
        assert positions.group(p) == g
