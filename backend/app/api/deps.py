import hmac
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.accounts import service
from app.config import settings
from app.db.models import Account, AccountSession
from app.db.session import get_session

Db = Annotated[Session, Depends(get_session)]
COOKIE = "sid"


def require(feature: str) -> Callable[[], None]:
    """A route dependency: 404 while the feature is off."""

    def check() -> None:
        if not settings.enabled(feature):
            raise HTTPException(404, "not found")

    return check


def _signed_in(request: Request, db: Session) -> tuple[Account, AccountSession] | None:
    token = request.cookies.get(COOKIE)
    if not token or not settings.enabled("accounts"):
        return None
    sess = service.find_session(db, token)
    user = db.get(Account, sess.account_id) if sess else None
    return (user, sess) if user and sess else None


def _forged(request: Request, sess: AccountSession) -> bool:
    if request.method in ("GET", "HEAD"):
        return False
    sent = request.headers.get("x-csrf-token", "")
    return not hmac.compare_digest(sent.encode(), sess.csrf.encode())


def optional_user(request: Request, db: Db) -> Account | None:
    """For game routes: a missing or forged token just means playing anonymously."""
    found = _signed_in(request, db)
    return found[0] if found and not _forged(request, found[1]) else None


def require_user(request: Request, db: Db) -> tuple[Account, AccountSession]:
    found = _signed_in(request, db)
    if found is None:
        raise HTTPException(401, "Sign in first.")
    if _forged(request, found[1]):
        raise HTTPException(403, "request refused")
    return found


User = Annotated[Account | None, Depends(optional_user)]
