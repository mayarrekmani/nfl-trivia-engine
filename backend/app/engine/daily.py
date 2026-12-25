"""The daily puzzle date and its seed: one puzzle per date, reset at 00:00 America/Toronto."""

import hashlib
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("America/Toronto")  # the one reset: runs, goals, streaks and prizes


def puzzle_date(now: datetime) -> date:
    return now.astimezone(ZONE).date()


def seconds_to_next(now: datetime) -> int:
    midnight = datetime.combine(puzzle_date(now) + timedelta(days=1), datetime.min.time(), ZONE)
    return int(midnight.timestamp() - now.timestamp())  # timestamps: correct across DST


def streak(played: set[date], today: date) -> int:
    """Consecutive days ending today, or yesterday while today is still to be played."""
    day = today if today in played else today - timedelta(days=1)
    n = 0
    while day in played:
        n, day = n + 1, day - timedelta(days=1)
    return n


def seed(day: date, kind: str) -> int:
    return int.from_bytes(hashlib.sha256(f"{day.isoformat()}:{kind}".encode()).digest()[:8])
