from datetime import UTC, datetime


def now() -> datetime:
    """The only time source; call as clock.now() so tests can replace it."""
    return datetime.now(UTC)
