"""R27: the default cutoff is the latest season with a completed Super Bowl (game_type SB)."""

import pytest
from factories import CUTOFF, LATEST
from fastapi.testclient import TestClient
from helpers import find_key, post
from sqlalchemy import text
from sqlalchemy.orm import Session

SCORE_SB = (
    "UPDATE games SET home_score = 31, away_score = 28"
    f" WHERE season = {LATEST} AND season_type = 'POST' AND game_type {{op}} 'SB'"
)
LATEST_POST = f"season = {LATEST} AND season_type = 'POST'"
SETUP = {
    "regular_season_only": [f"DELETE FROM games WHERE {LATEST_POST}"],
    "wild_card_and_divisional_no_sb_row": [
        f"DELETE FROM games WHERE {LATEST_POST}",
        *(
            "INSERT INTO games (game_id, season, season_type, game_type, week,"
            " home_score, away_score)"
            f" VALUES ('x_{gt}', {LATEST}, 'POST', '{gt}', {wk}, 20, 10)"
            for gt, wk in (("WC", 19), ("DIV", 20))
        ),
    ],
    "sb_row_without_scores": [],  # the factory's default for the latest season
    "sb_row_with_one_score": [f"UPDATE games SET home_score = 20 WHERE {LATEST_POST}"],
}


def default_cutoff(client: TestClient) -> tuple[int, int]:
    session = post(client, "/game/session", mode="statistical_roulette")
    return find_key(client.get("/meta").json(), "cutoff"), session["settings"]["season_range"][1]


@pytest.mark.parametrize("state", SETUP)
def test_R27_unfinished_latest_season_keeps_the_previous_cutoff(
    client: TestClient, db: Session, state: str
) -> None:
    for stmt in SETUP[state]:
        db.execute(text(stmt))
    assert default_cutoff(client) == (CUTOFF, CUTOFF)


def test_R27_completed_super_bowl_moves_the_cutoff_to_that_season(
    client: TestClient, db: Session
) -> None:
    db.execute(text(SCORE_SB.format(op="=")))
    assert default_cutoff(client) == (LATEST, LATEST)


def test_R27_only_the_super_bowl_counts_not_other_playoff_rounds(
    client: TestClient, db: Session
) -> None:
    db.execute(text(SCORE_SB.format(op="!=")))
    assert default_cutoff(client) == (CUTOFF, CUTOFF)
