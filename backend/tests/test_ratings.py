"""R308, R309: the committed catalogue against the committed fame table. Extend
catalogue_pairs.csv to add a "this player should outrate that one" check."""

import csv
import json
from pathlib import Path

from app.engine import tuning as t
from app.nfl import positions

BACKEND = Path(__file__).resolve().parents[1]
CARDS = json.loads((BACKEND / "catalogue" / "cards.json").read_text(encoding="utf-8"))
TIER = {
    r["player_id"]: r["tier"]
    for r in csv.DictReader((BACKEND / "fame" / "fame.csv").open(encoding="utf-8"))
}
# Easy-tier kickers, punters and linemen: the data holds no stats to rate them from (B4)
NO_STATS = set(
    "00-0016919 00-0019646 00-0023853 00-0024270 00-0027857 00-0028129 00-0028664 00-0029592 "
    "00-0029597 00-0029822 00-0030441 00-0031136 00-0031203 00-0031442 00-0032726 00-0033303 "
    "00-0033538 00-0033904".split()
)


def test_R308_every_easy_tier_player_with_stats_has_a_card() -> None:
    easy = {p for p, tier in TIER.items() if tier == "easy"}
    assert len(easy) == 300
    assert easy - {c["player_id"] for c in CARDS} == NO_STATS


def test_R308_the_stars_the_qa_run_missed_have_cards() -> None:
    names = {c["display_name"] for c in CARDS}
    stars = ("Josh Allen", "Lamar Jackson", "Justin Jefferson", "Adrian Peterson", "Calvin Johnson")
    assert set(stars) <= names


def test_R309_each_positions_top_ten_are_easy_or_medium() -> None:
    for group in positions.GROUPS:
        mine = [c for c in CARDS if positions.group(c["position"]) == group]
        top = sorted(mine, key=lambda c: (-c["overall_rating"], c["card_id"]))[:10]
        assert [TIER.get(c["player_id"]) for c in top if TIER.get(c["player_id"]) == "hard"] == []
        assert all(TIER.get(c["player_id"]) in ("easy", "medium") for c in top), group


def test_R309_no_hard_tier_player_is_legend_or_iconic() -> None:
    hard = [c for c in CARDS if TIER.get(c["player_id"], "hard") == "hard"]
    assert not [c for c in hard if c["card_series"] == "Legend" or c["rarity"] == "Iconic"]


def test_R309_stars_outrate_role_players() -> None:
    best: dict[str, int] = {}
    for c in CARDS:
        best[c["player_id"]] = max(best.get(c["player_id"], 0), c["overall_rating"])
    with (BACKEND / "tests" / "catalogue_pairs.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            assert best[r["star_id"]] > best[r["role_id"]], r["note"]


def test_R309_rarity_never_goes_against_the_rating() -> None:
    by_rating = sorted(CARDS, key=lambda c: c["overall_rating"])
    ranks = [t.RARITIES.index(c["rarity"]) for c in by_rating]
    assert ranks == sorted(ranks)


def test_R309_every_first_catalogue_card_id_is_still_there() -> None:
    assert len({c["card_id"] for c in CARDS}) == len(CARDS) >= 338
