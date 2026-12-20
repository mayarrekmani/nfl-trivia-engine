from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_session

Db = Annotated[Session, Depends(get_session)]


def require(feature: str) -> Callable[[], None]:
    """A route dependency: 404 while the feature is off."""

    def check() -> None:
        if not settings.enabled(feature):
            raise HTTPException(404, "not found")

    return check
