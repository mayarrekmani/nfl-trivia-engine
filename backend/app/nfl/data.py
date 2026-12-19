"""Facts about the loaded data: cutoff, seasons, release."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import DataImport, Player

FIRST_SEASON = 1999


@dataclass
class DataInfo:
    seasons: list[int]
    cutoff: int
    release: str | None
    source_updated_at: datetime | None
    imported_at: datetime | None


def info(db: Session) -> DataInfo:
    # shortcut: assumes every season between the first and last player season is loaded (the
    # distinct scan of the stats table costs ~20 ms); revisit if ingestion ever loads gaps.
    lo, hi = db.execute(select(func.min(Player.first_season), func.max(Player.last_season))).one()
    seasons = list(range(max(lo, FIRST_SEASON), hi + 1)) if lo and hi else []
    # cutoff: the last season whose Super Bowl has both scores; else the season before the newest
    cutoff = db.scalar(
        text(
            "SELECT MAX(season) FROM games WHERE game_type = 'SB' "
            "AND home_score IS NOT NULL AND away_score IS NOT NULL"
        )
    )
    # provenance describes the statistics, not the other datasets of the same import
    imp = (
        db.execute(
            select(DataImport)
            .where(DataImport.dataset == "stats")
            .order_by(DataImport.imported_at.desc())
        )
        .scalars()
        .first()
    )
    latest = seasons[-1] if seasons else FIRST_SEASON
    return DataInfo(
        seasons,
        min(cutoff, latest) if cutoff else (seasons[-2] if len(seasons) > 1 else latest),
        imp.source_release if imp else None,
        imp.source_updated_at if imp else None,
        imp.imported_at if imp else None,
    )
