from collections.abc import Callable, Iterator
from typing import Any

import pandas as pd
import pytest
from sqlalchemy import Engine, text

from app.db.models import Base
from ingest.transform import STATS

Raw = dict[str, pd.DataFrame]


def weekly(rows: list[dict[str, Any]]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    for c in STATS:
        if c not in df:
            df[c] = 0.0
    return df


@pytest.fixture
def make_raw() -> Callable[..., Raw]:
    def build(stats: list[dict[str, Any]], players: list[str] | None = None) -> Raw:
        ids = players or ["P1", "P2"]
        return {
            "players": pd.DataFrame(
                {
                    "gsis_id": ids,
                    "display_name": [f"Tj Player{i}" for i in range(len(ids))],
                    "first_name": "Tj",
                    "last_name": [f"Player{i}" for i in range(len(ids))],
                    "common_first_name": "T.J.",
                    "football_name": "Tj",
                    "suffix": None,
                    "position": "WR",
                    "position_group": "WR",
                    "birth_date": "1990-01-01",
                    "headshot": None,
                    "status": "ACT",
                }
            ),
            "teams": pd.DataFrame(
                {
                    "team_abbr": ["NE", "MIN", "LV", "OAK", "LAC", "SD", "LA", "STL", "LAR"],
                    "team_name": "n",
                    "team_nick": "n",
                    "team_logo_espn": None,
                    "team_color": None,
                    "team_color2": None,
                }
            ),
            "schedules": pd.DataFrame(
                {
                    "game_id": ["g1", "g2"],
                    "season": 2010,
                    "game_type": ["REG", "SB"],
                    "week": [1, 21],
                    "gameday": "2010-09-12",
                    "home_team": ["OAK", "NE"],
                    "away_team": ["SD", "STL"],
                    "home_score": 1,
                    "away_score": 2,
                }
            ),
            "stats": weekly(stats),
        }

    return build


META = {
    "players": {"release": "players", "source_updated_at": "2026-12-19 03:05:10 EST", "rows": 2}
}


@pytest.fixture
def clean(engine: Engine) -> Iterator[Engine]:
    def wipe() -> None:
        with engine.begin() as c:
            names = ", ".join(t.name for t in Base.metadata.sorted_tables)
            c.execute(text(f"TRUNCATE {names} CASCADE"))

    wipe()
    yield engine
    wipe()
