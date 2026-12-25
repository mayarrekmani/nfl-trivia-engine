import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts import boards, service
from app.api.deps import COOKIE, Db, User, require, require_user
from app.config import settings
from app.db.models import Account, AccountSession, PlayerProgress

router = APIRouter(prefix="/account", dependencies=[Depends(require("accounts"))])
public = APIRouter(prefix="/boards", dependencies=[Depends(require("accounts"))])

Password = Annotated[str, Field(min_length=8, max_length=128)]


class Credentials(BaseModel):
    username: Annotated[str, Field(max_length=40)]
    password: Password


class ChangeIn(BaseModel):
    password: Password
    new_password: Password


class DeleteIn(BaseModel):
    password: Password


class Standing(BaseModel):
    mode: str
    rank: int
    score: int


class Profile(BaseModel):
    username: str
    csrf: str
    streak: int
    standings: list[Standing]


class Row(BaseModel):
    rank: int
    username: str
    score: int
    avatar: dict[str, int | str] | None = None


class Board(BaseModel):
    entries: list[Row]
    you: Row | None
    around: list[Row] = []  # you with the rows just above and below


def own_page(request: Request) -> None:
    """A header another site cannot send without our permission: no cross-site sign-in."""
    if request.headers.get("x-requested-with") != "nfl-trivia":
        raise HTTPException(403, "request refused")


def _profile(db: Session, user: Account, sess: AccountSession) -> Profile:
    mine = []
    for mode in boards.MODES:
        if mode == "endless":  # practice since v1.5.0: no board to stand on
            continue
        row = boards.board(db, mode, "all", user.id)[1]
        if row:
            mine.append(Standing(mode=mode, rank=row.rank, score=row.score))
    return Profile(
        username=user.username,
        csrf=sess.csrf,
        streak=boards.streak(db, user.id),
        standings=mine,
    )


def _sign_in(db: Session, request: Request, response: Response, user: Account) -> Profile:
    if old := request.cookies.get(COOKIE):  # never keep a session id the browser arrived with
        db.execute(delete(AccountSession).where(AccountSession.token_hash == service.digest(old)))
    token, sess = service.open_session(db, user)
    out = _profile(db, user, sess)
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(service.SESSION_LIFE.total_seconds()),
        httponly=True,
        secure=True,
        samesite="lax",
    )
    return out


def _confirm(db: Session, user: Account, password: str) -> None:
    if service.locked_out(user.username):
        raise HTTPException(429, "Too many wrong passwords. Wait 15 minutes.")
    if not service.check_password(db, user.username, password):
        raise HTTPException(403, "Wrong password.")


@router.post("/signup", response_model=Profile, status_code=201, dependencies=[Depends(own_page)])
def signup(body: Credentials, request: Request, response: Response, db: Db) -> Profile:
    if why := service.refused(body.username):
        raise HTTPException(422, why)
    user = Account(
        id=uuid.uuid4(),
        username=body.username,
        skeleton=service.skeleton(body.username),
        password_hash=service.hasher.hash(body.password),
    )
    try:
        with db.begin_nested():
            db.add(user)
    except IntegrityError:
        raise HTTPException(409, "That username is taken or too like another one.") from None
    return _sign_in(db, request, response, user)


@router.post("/login", response_model=Profile, dependencies=[Depends(own_page)])
def login(body: Credentials, request: Request, response: Response, db: Db) -> Profile:
    if service.locked_out(body.username):
        raise HTTPException(429, "Too many wrong passwords. Wait 15 minutes.")
    user = service.check_password(db, body.username, body.password)
    if user is None:
        raise HTTPException(401, "Wrong username or password.")
    return _sign_in(db, request, response, user)


@router.get("/me", response_model=Profile)
def me(user: Annotated[tuple[Account, AccountSession], Depends(require_user)], db: Db) -> Profile:
    return _profile(db, *user)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    user: Annotated[tuple[Account, AccountSession], Depends(require_user)],
    db: Db,
) -> None:
    db.delete(user[1])
    db.commit()
    response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="lax")


@router.post("/password", response_model=Profile)
def change_password(
    body: ChangeIn,
    request: Request,
    response: Response,
    user: Annotated[tuple[Account, AccountSession], Depends(require_user)],
    db: Db,
) -> Profile:
    account = user[0]
    _confirm(db, account, body.password)
    account.password_hash = service.hasher.hash(body.new_password)
    db.execute(delete(AccountSession).where(AccountSession.account_id == account.id))  # everywhere
    return _sign_in(db, request, response, account)


@router.post("/delete", status_code=204)
def delete_account(
    body: DeleteIn,
    response: Response,
    user: Annotated[tuple[Account, AccountSession], Depends(require_user)],
    db: Db,
) -> None:
    _confirm(db, user[0], body.password)
    service.delete_account(db, user[0])
    db.commit()
    response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="lax")


def _row(r: Any, looks: dict[uuid.UUID, Any]) -> Row:
    look = looks.get(r.id)  # left out of the response when there is none
    return Row(
        rank=r.rank, username=r.username, score=r.score, **({"avatar": look} if look else {})
    )


def _looks(db: Session, ids: list[uuid.UUID]) -> dict[uuid.UUID, Any]:
    if not (settings.enabled("arcade") and settings.enabled("avatar")):
        return {}
    rows = db.scalars(select(PlayerProgress).where(PlayerProgress.account_id.in_(ids)))
    return {r.account_id: r.state.get("avatar") for r in rows if r.account_id}


@public.get("", response_model=Board, response_model_exclude_unset=True)
def read_board(
    db: Db,
    user: User,
    mode: Literal[
        "daily",
        "grid",
        "player_identification",
        "statistical_roulette",
        "random_generator",
        "career_detective",
        "endless",
    ] = "daily",
    period: Literal["daily", "all"] = "daily",
    difficulty: Literal["easy", "medium", "hard", "expert"] | None = None,
) -> Board:
    level = difficulty if settings.enabled("difficulty") else None
    top, mine, near = boards.board(db, mode, period, user.id if user else None, level)
    looks = _looks(db, [r.id for r in (*top, *near)] + ([mine.id] if mine else []))
    out = Board(entries=[_row(r, looks) for r in top], you=_row(mine, looks) if mine else None)
    if near:
        out.around = [_row(r, looks) for r in near]
    return out
