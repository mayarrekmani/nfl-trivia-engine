"""R958: the practice opponent is matched so a sensible player wins about half the time."""

from app.engine import tuning as t
from app.nfl import battles
from balance_battles import catalogue, rates


def test_R958_the_matched_win_rate_is_between_45_and_60_percent() -> None:
    cards = catalogue()  # the committed cards, the ones the site loads
    sensible, _ = rates(cards, cards, 2000, None, True)
    careless, _ = rates(cards, cards, 2000, None, False)
    assert 0.45 <= sensible["won"] <= 0.60, sensible
    assert careless["won"] < sensible["won"], careless
    for mine in (75.0, 92.0, 97.0):
        assert mine < battles.practice_target(mine) <= mine + max(e for _, e in t.PRACTICE_EDGE)
