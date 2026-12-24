"""Usernames, passwords, sign-in sessions and account deletion. Sport-neutral.

No email is kept, so there is no password reset.
"""

import hashlib
import re
import secrets
import time
import uuid
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import delete, inspect, select
from sqlalchemy.orm import Session

from app.accounts import caller
from app.db.models import (
    Account,
    AccountSession,
    BattleHand,
    BattleProgress,
    BattleResult,
    CardInventory,
    DailyPrize,
    GameSession,
    PackOpening,
    PlayerProgress,
    Question,
    Season,
    SeasonGame,
    SessionOwner,
    SessionPlayer,
    UserAnswer,
    UserStats,
    WalletEntry,
    XpAward,
)
from app.engine import clock

# argon2id with OWASP's small-memory setting, so a few sign-ins at once fit a 512 MB server
hasher = PasswordHasher(time_cost=2, memory_cost=19_456, parallelism=1)
_DECOY = hasher.hash("no account has this password")

SESSION_LIFE = timedelta(days=30)
NAME = re.compile(r"[A-Za-z0-9_]{3,20}")
# compared against the skeleton, so spelling with digits or underscores does not get past
RESERVED = ("admin", "moderator", "support", "official", "system", "anonymous", "nfltrivia", "root")
OFFENSIVE = ("fuck", "shit", "cunt", "nigger", "nigga", "faggot", "rape", "nazi", "hitler",
             "whore", "bitch", "penis", "vagina", "porn", "retard", "kike", "chink")  # fmt: skip
_LOOKALIKE = str.maketrans("0134578i", "oleastbl", "_")

MAX_FAILS, FAIL_WINDOW = 10, 15 * 60
# shortcut: counts live in this process, use a shared store when running several workers
_fails: dict[str, list[float]] = {}


def skeleton(name: str) -> str:
    """Names that look alike share one skeleton: case, underscores, 0/o, 1/i/l and the like."""
    return name.lower().translate(_LOOKALIKE)


def refused(name: str) -> str | None:
    """Why this username cannot be used, or None."""
    if not NAME.fullmatch(name):
        return "Use 3 to 20 letters, numbers or underscores."
    bones = skeleton(name)
    if any(skeleton(w) in bones for w in RESERVED + OFFENSIVE):
        return "Choose a different username."
    return None


def locked_out(name: str) -> bool:
    key = skeleton(name)
    recent = [t for t in _fails.pop(key, []) if time.monotonic() - t < FAIL_WINDOW]
    if recent:  # names with nothing recent are forgotten
        _fails[key] = recent
    return len(recent) >= MAX_FAILS


def check_password(db: Session, name: str, password: str) -> Account | None:
    user = db.scalar(select(Account).where(Account.skeleton == skeleton(name)))
    if user is not None and user.username.lower() != name.lower():
        user = None
    try:  # hash even for an unknown name, so timing does not tell which names exist
        hasher.verify(user.password_hash if user else _DECOY, password)
    except VerificationError:
        user = None
    if user is None:
        _fails.setdefault(skeleton(name), []).append(time.monotonic())
    return user


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def open_session(db: Session, user: Account) -> tuple[str, AccountSession]:
    """A new random token every time; only its hash is stored."""
    now, token = clock.now(), secrets.token_urlsafe(32)
    db.execute(delete(AccountSession).where(AccountSession.expires_at < now))
    row = AccountSession(
        token_hash=digest(token),
        account_id=user.id,
        csrf=secrets.token_urlsafe(32),
        expires_at=now + SESSION_LIFE,
    )
    db.add(row)
    db.flush()
    return token, row


def find_session(db: Session, token: str) -> AccountSession | None:
    row = db.get(AccountSession, digest(token))
    return row if row is not None and row.expires_at > clock.now() else None


_players_ready = False


def _players(db: Session) -> bool:
    """main deploys before the owner migrates: until 0015, anonymous rounds are unowned."""
    global _players_ready
    _players_ready = _players_ready or inspect(db.connection()).has_table(
        SessionPlayer.__tablename__
    )
    return _players_ready


def own(db: Session, session_id: uuid.UUID, user: Account | None) -> None:
    """A new game session belongs to the account, else to the anonymous browser that asked."""
    if user is not None:
        db.add(SessionOwner(session_id=session_id, account_id=user.id))
    elif (anon := caller.player.get()) and _players(db):
        db.add(SessionPlayer(session_id=session_id, player=anon))
    db.flush()


def may_play(db: Session, session_id: uuid.UUID, user: Account | None) -> bool:
    """A session is played only by who started it. Sessions from before ownership stay open."""
    if owner := db.get(SessionOwner, session_id):
        return user is not None and owner.account_id == user.id
    anon = db.get(SessionPlayer, session_id) if _players(db) else None
    return anon is None or anon.player == caller.player.get()


def adopt_open(db: Session, anon: uuid.UUID, account_id: uuid.UUID) -> None:
    """At sign-up import, the browser's unanswered rounds (an open trivia or clutch question) follow
    the account. Nothing with a correct answer moves, so no past score reaches a board."""
    if not _players(db):
        return
    scored = select(Question.session_id).join(UserAnswer, UserAnswer.question_id == Question.id)
    mine = db.scalars(
        select(SessionPlayer)
        .join(GameSession, GameSession.id == SessionPlayer.session_id)
        .where(
            SessionPlayer.player == anon,
            GameSession.mode.in_(
                ("player_identification", "statistical_roulette", "career_detective")
            ),
            SessionPlayer.session_id.not_in(scored.where(UserAnswer.result == "correct")),
        )
    )
    for row in list(mine):
        db.add(SessionOwner(session_id=row.session_id, account_id=account_id))
        db.delete(row)
    db.flush()


def delete_account(db: Session, user: Account) -> None:
    ids = list(
        db.scalars(select(SessionOwner.session_id).where(SessionOwner.account_id == user.id))
    )
    rounds = select(Question.id).where(Question.session_id.in_(ids))
    db.execute(delete(UserAnswer).where(UserAnswer.question_id.in_(rounds)))
    db.execute(delete(Question).where(Question.session_id.in_(ids)))
    db.execute(delete(UserStats).where(UserStats.session_id.in_(ids)))
    db.execute(delete(SessionOwner).where(SessionOwner.account_id == user.id))
    db.execute(delete(GameSession).where(GameSession.id.in_(ids)))
    db.execute(delete(AccountSession).where(AccountSession.account_id == user.id))
    if inspect(db.connection()).has_table(PlayerProgress.__tablename__):  # not yet migrated
        mine = select(PlayerProgress.id).where(PlayerProgress.account_id == user.id)
        db.execute(delete(XpAward).where(XpAward.progress_id.in_(mine)))
        if inspect(db.connection()).has_table(Season.__tablename__):
            seasons = select(Season.id).where(Season.progress_id.in_(mine))
            db.execute(delete(SeasonGame).where(SeasonGame.season_id.in_(seasons)))
            db.execute(delete(Season).where(Season.progress_id.in_(mine)))
        if inspect(db.connection()).has_table(BattleProgress.__tablename__):
            db.execute(delete(BattleProgress).where(BattleProgress.progress_id.in_(mine)))
        if inspect(db.connection()).has_table(DailyPrize.__tablename__):
            db.execute(delete(DailyPrize).where(DailyPrize.progress_id.in_(mine)))
        if inspect(db.connection()).has_table(BattleHand.__tablename__):
            db.execute(delete(BattleHand).where(BattleHand.progress_id.in_(mine)))
            db.execute(delete(BattleResult).where(BattleResult.progress_id.in_(mine)))
        for table in (CardInventory, WalletEntry, PackOpening):  # H5, H6; may not be migrated
            if inspect(db.connection()).has_table(table.__tablename__):
                db.execute(delete(table).where(table.progress_id.in_(mine)))
        db.execute(delete(PlayerProgress).where(PlayerProgress.account_id == user.id))
    db.execute(delete(Account).where(Account.id == user.id))
