"""XP for finished rounds. The client names a round; every number comes from the stored answers."""

import uuid
from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User, require, require_user
from app.api.game import _locked, _session
from app.config import settings
from app.db.models import (
    Account,
    AccountSession,
    GameSession,
    PlayerProgress,
    Question,
    UserAnswer,
    XpAward,
)
from app.engine import avatar, clock, counts, progress, quests, rounds
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import (
    battles,
    cardbonus,
    completion,
    daily,
    dreamspin,
    gifts,
    inventory,
    packs,
    rewards,
    rollcall,
    season,
)
from app.nfl import today as daily_goals

router = APIRouter(prefix="/progress", dependencies=[Depends(require("arcade"))])

# the anonymous browser's own secret
Anon = Annotated[uuid.UUID | None, Header(alias="x-player")]


class Quest(BaseModel):
    title: str
    value: int
    goal: int
    weekly: bool
    xp: int


def _on() -> set[str]:
    return {f for f in ("grid", "detective", "dreamteam", "endless") if settings.enabled(f)}


class Gift(BaseModel):
    level: int
    coins: int
    pack: str | None


class Snapshot(BaseModel):
    xp: int
    level: int
    title: str
    level_xp: int
    level_need: int
    streak: int
    multiplier: float
    best_streak: int
    day_streak: int
    days_played: int
    best_day_streak: int
    freezes: int
    rounds: int
    correct: int
    modes: dict[str, dict[str, int]]
    imported: bool
    avatar: dict[str, int | str] | None = None
    next_unlock: int | None = None  # the level that gives the next avatar part
    difficulty: Literal["easy", "medium", "hard", "expert"] = "easy"  # the remembered choice
    quests: list[Quest] = []
    next_gift: Gift | None = None
    unclaimed: list[Gift] = []  # level rewards waiting to be claimed
    howto: bool = False  # the first-visit walkthrough was seen on this account


class CardBonus(BaseModel):
    player: str
    rarity: str
    xp: int


class Reward(BaseModel):
    xp: int
    correct: int
    level_up: bool
    progress: Snapshot
    achievements: list[str] = []  # just earned, by title
    card_bonus: list[CardBonus] = []  # for named players whose card is owned
    quests: list[str] = []  # just finished
    coins: int = 0  # paid for this round (flag `packs`)
    points: int = 0  # the score of this round's accepted answers
    collection: dict[str, int] | None = None  # cards owned and in the catalogue
    day_up: bool = False  # this round was the first of the day and moved the day streak
    coins_total: int | None = None
    gifts: list[Gift] = []  # one per level reached by this round
    streak_pack: str | None = None  # title of a surprise pack now waiting
    pack_price: int | None = None  # of a Standard pack


def snapshot(state: progress.State) -> Snapshot:
    n, into, need = progress.level(state["xp"])
    return Snapshot.model_validate(
        state
        | {
            "level": n,
            "title": progress.title(n),
            "level_xp": into,
            "level_need": need,
            "multiplier": progress.multiplier(state["streak"]),
            "day_streak": state["days"]["streak"],
            "days_played": state["days"]["played"],
            "best_day_streak": state["days"].get("best", state["days"]["streak"]),
            "freezes": state["days"]["freezes"],
            "imported": state.get("imported", False),
            "next_unlock": avatar.next_unlock(n),
            "next_gift": gifts.next_gift(n) if settings.enabled("packs") else None,
            "unclaimed": gifts.unclaimed(state) if settings.enabled("packs") else [],
            "quests": quests.view(state, calendar.puzzle_date(clock.now()), _on())
            if settings.enabled("quests")
            else [],
        }
    )


def _row(db: Session, user: Account | None, anon: uuid.UUID | None) -> PlayerProgress:
    """The player's row, created on first use and locked."""
    if user is not None:
        key = PlayerProgress.account_id == user.id
        values: dict[str, object] = {"id": uuid.uuid4(), "account_id": user.id}
    elif anon is not None:
        key = PlayerProgress.id == anon
        values = {"id": anon}
    else:
        raise HTTPException(422, "no player")
    db.execute(
        insert(PlayerProgress).values(**values, state=progress.new_state()).on_conflict_do_nothing()
    )
    # populate_existing: a row read before the lock was taken may be out of date
    locked = select(PlayerProgress).where(key).with_for_update()
    row = db.scalars(locked.execution_options(populate_existing=True)).one()
    if user is None and row.account_id is not None:
        raise HTTPException(404, "not found")
    return row


class DifficultyIn(BaseModel):
    difficulty: Literal["easy", "medium", "hard", "expert"]


@router.post("/difficulty", response_model=Snapshot, dependencies=[Depends(require("difficulty"))])
def choose_difficulty(body: DifficultyIn, db: Db, user: User, x_player: Anon = None) -> Snapshot:
    """Remember the level this player plays at; each round still starts from the server."""
    row = _row(db, user, x_player)
    row.state = row.state | {"difficulty": body.difficulty}
    out = snapshot(row.state)
    db.commit()
    return out


@router.post("/howto", response_model=Snapshot)
def howto_seen(
    user: Annotated[tuple[Account, AccountSession], Depends(require_user)], db: Db
) -> Snapshot:
    """Anonymous browsers remember this themselves."""
    row = _row(db, user[0], None)
    row.state = row.state | {"howto": True}
    out = snapshot(row.state)
    db.commit()
    return out


@router.get("", response_model=Snapshot)
def read(db: Db, user: User, x_player: Anon = None) -> Snapshot:
    """Reading creates nothing."""
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    row = db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None
    return snapshot(row.state if row else progress.new_state())


def _worth(db: Session, q: Question, mode: str, streak: int, done: bool) -> tuple[int, int]:
    """(XP before the daily caps, correct answers) for an ended round; `done`: not given up."""
    answers = db.scalars(
        select(UserAnswer).where(UserAnswer.question_id == q.id).order_by(UserAnswer.id)
    ).all()
    right = [a for a in answers if a.result == "correct"]
    if mode == "dream_team":
        right = right if q.payload.get("result") else []
        at = q.revealed_at
    else:
        at = right[0].created_at if right else None
    if right and at and q.started_at:
        if (at - q.started_at).total_seconds() < t.MIN_SECONDS:
            return 0, 0
    if not done:  # only what was validly picked, and never a correct round
        return min(t.GIVE_UP_XP_CAP, t.XP_GIVE_UP_PICK * len(right)), 0
    if not right:
        return (t.XP_TRIED if any(a.result == "incorrect" for a in answers) else 0), 0
    if mode == "dream_team":
        return round(q.payload["result"]["percent"] * t.XP_PER_PERCENT), 1
    if q.mode == "grid":
        base: float = t.XP_GRID_CELL * len(right)
    else:
        base = t.XP_CORRECT * t.DIFFICULTY[q.payload["public"]["difficulty"]] * len(right)
    return round(base * progress.multiplier(streak)), len(right)


def _spent(db: Session, row: PlayerProgress, *where: object) -> int:
    today = calendar.puzzle_date(clock.now())
    q = select(func.coalesce(func.sum(XpAward.xp), 0)).where(
        XpAward.progress_id == row.id,
        XpAward.day == today,
        *where,  # type: ignore[arg-type]
    )
    return db.scalar(q) or 0


def _event(
    db: Session, row: PlayerProgress, q: Question, sess: GameSession, correct: int
) -> dict[str, object]:
    """What this round did, read from the stored answers."""
    first = db.scalar(
        select(func.min(UserAnswer.created_at)).where(
            UserAnswer.question_id == q.id, UserAnswer.result == "correct"
        )
    )
    named = db.scalar(
        select(func.count(func.distinct(UserAnswer.player_id)))
        .join(XpAward, XpAward.question_id == UserAnswer.question_id)
        .where(XpAward.progress_id == row.id, XpAward.correct > 0, UserAnswer.result == "correct")
    )
    endless = sess.mode == "endless"
    stats = rounds.stats_of(db, sess.id)
    step = select(func.count()).where(Question.session_id == sess.id)
    return {
        "mode": sess.mode,
        "correct": correct,
        # a lineup takes eight picks, so its first one says nothing about speed
        "seconds": (first - q.started_at).total_seconds()
        if first and q.started_at and sess.mode != "dream_team"
        else None,
        "difficulty": q.payload["public"].get("difficulty"),
        "surprise": q.payload["public"].get("surprise"),
        "hour": clock.now().astimezone(calendar.ZONE).hour,
        "percent": (q.payload.get("result") or {}).get("percent", 0) if correct else 0,
        "score": stats.score if endless else 0,
        "step": (db.scalar(step) or 0) if endless else 0,
        "named": named or 0,
    }


def _step_paid(db: Session, row: PlayerProgress, q: Question) -> bool:
    """Has this player been paid for this step of this day's run?"""
    tag, mine = q.payload["daily"], Question.payload["daily"]
    found = (
        select(XpAward.question_id)
        .join(Question, Question.id == XpAward.question_id)
        .where(
            XpAward.progress_id == row.id,
            mine["day"].astext == tag["day"],
            mine["slot"].astext == str(tag["slot"]),
        )
        .limit(1)
    )
    return db.scalar(found) is not None


def _drop_paid_steps(db: Session, mine: PlayerProgress, other: PlayerProgress) -> None:
    """Importing a guest's copy never pays a run step the account was already paid for."""
    q = select(XpAward, Question.payload["daily"]).join(
        Question, Question.id == XpAward.question_id
    )
    paid = {
        (tag["day"], tag["slot"])
        for _, tag in db.execute(q.where(XpAward.progress_id == mine.id))
        if tag and tag.get("run")
    }
    for award, tag in db.execute(q.where(XpAward.progress_id == other.id)).all():
        if tag and tag.get("run") and (tag["day"], tag["slot"]) in paid:
            other.state = other.state | {"xp": max(0, other.state["xp"] - award.xp)}
            packs.unearn(db, other.id, str(award.question_id))
            db.delete(award)
    db.flush()


@router.post("/claim", response_model=Reward)
def claim(body: s.RevealIn, db: Db, user: User, x_player: Anon = None) -> Reward:
    q = _locked(db, body.challenge_id, user)
    assert q.session_id is not None
    sess = _session(db, q.session_id)
    if not rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round not finished")
    old = clock.now() - q.created_at > timedelta(hours=t.CLAIM_HOURS)
    if old or db.get(XpAward, q.id) is not None:  # paid once, to whoever claimed first
        # no row is created here, or re-claiming with new IDs would fill the table
        return Reward(xp=0, correct=0, level_up=False, progress=read(db, user, x_player))
    row = _row(db, user, x_player)
    before = progress.level(row.state["xp"])[0]
    day_before = row.state["days"]["last"]
    mode = sess.mode
    run = mode == "daily" and daily.step_of(q) is not None
    if run and _step_paid(db, row, q):  # the same step, replayed from a fresh session
        return Reward(xp=0, correct=0, level_up=False, progress=read(db, user, x_player))
    done = completion.completed(db, q)
    xp, correct = _worth(db, q, mode, row.state["streak"], done)
    if correct and q.payload["public"].get("surprise"):
        xp *= t.SURPRISE_XP
    if run and correct:
        xp *= t.RUN_XP
    if not correct:
        xp = min(xp, max(0, t.TRIED_DAILY_CAP - _spent(db, row, XpAward.correct == 0)))
    xp = min(xp, max(0, t.MODE_DAILY_CAP - _spent(db, row, XpAward.mode == mode)))
    today = calendar.puzzle_date(clock.now())
    db.add(
        XpAward(
            question_id=q.id,
            progress_id=row.id,
            day=today,
            mode=mode,
            xp=xp,
            correct=correct,
            created_at=clock.now(),
        )  # fmt: skip
    )
    if settings.enabled("quests"):  # chosen at the level held before this round
        row.state = row.state | {"quests": quests.current(row.state, today, _on())}
    row.state = progress.record(row.state, mode, xp, correct, today, done)
    earned: list[str] = []
    finished: list[str] = []
    if settings.enabled("quests") and done:
        db.flush()
        event = _event(db, row, q, sess, correct)
        row.state, earned, finished = quests.apply(row.state, event, today, _on())
    if settings.enabled("quests") and not done:
        row.state = quests.broke(row.state)
    q.payload = q.payload | {"no_card": True}  # cards come only from packs (R323)
    bonus: list[dict[str, object]] = []
    if settings.enabled("ultimate") and correct:
        db.flush()
        bonus = cardbonus.award(db, row, q, today)
    coins, total = 0, None
    got: list[gifts.Gift] = []
    surprise = None
    if settings.enabled("packs"):
        rate = t.RUN_COIN_RATE if run and correct else t.COIN_RATE
        coins = packs.earn(db, row.id, xp, str(q.id), today, rate)
        got = gifts.settle(row, before)
        if correct and xp:  # nothing once the mode's daily XP is used up
            surprise = gifts.streak_pack(row, q.id.hex)
        db.flush()
        total = packs.balance(db, row.id)
    if bonus:  # kept so a run summary can add up what was paid (R926)
        q.payload = q.payload | {"bonus_xp": sum(int(str(b["xp"])) for b in bonus)}
    points = db.scalar(
        select(func.coalesce(func.sum(UserAnswer.points), 0)).where(UserAnswer.question_id == q.id)
    )
    out = Reward(
        coins=coins,
        points=int(points or 0),
        collection=daily_goals.collection(db, row.id) if total is not None else None,
        day_up=row.state["days"]["last"] != day_before,
        card_bonus=[CardBonus.model_validate(b) for b in bonus],
        coins_total=total,
        gifts=[Gift.model_validate(g) for g in got],
        streak_pack=surprise,
        pack_price=t.PACKS["standard"]["price"] if total is not None else None,
        achievements=[quests.FLAT[a][1] for a in earned],
        quests=finished,
        xp=xp,
        correct=correct,
        level_up=progress.level(row.state["xp"])[0] > before,
        progress=snapshot(row.state),
    )
    counts.count(db, "reward_shown")
    db.commit()
    return out


class Lineup(BaseModel):
    percent: float
    grade: str
    day: date
    players: list[str]


@router.get("/lineups", response_model=list[Lineup])
def lineups(db: Db, user: User, x_player: Anon = None) -> list[Lineup]:
    """Your five best paid Dream Team rounds. Reading creates nothing."""
    if not (user or x_player):
        return []
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    result = Question.payload["result"]
    rows = db.execute(
        select(result, XpAward.day)
        .join(XpAward, XpAward.question_id == Question.id)
        .join(PlayerProgress, PlayerProgress.id == XpAward.progress_id)
        .where(where, XpAward.mode == "dream_team", XpAward.correct > 0)
        .order_by(result["percent"].as_float().desc(), XpAward.created_at)
        .limit(5)
    )
    return [
        Lineup(
            percent=r["percent"],
            grade=dreamspin.grade(r["percent"]),  # classic results store none
            day=day,
            players=[p["name"] for p in r["lineup"] if p["name"]],
        )
        for r, day in rows
    ]


class ImportIn(BaseModel):
    player: uuid.UUID


@router.post("/import", response_model=Snapshot)
def import_local(
    body: ImportIn,
    user: Annotated[tuple[Account, AccountSession], Depends(require_user)],
    db: Db,
) -> Snapshot:
    """Once per account and once per browser record. Imported XP never touches ranked boards."""
    mine = _row(db, user[0], None)
    other = db.get(PlayerProgress, body.player, with_for_update=True)
    if other is None or other.account_id is not None or other.state.get("merged"):
        raise HTTPException(409, "there is nothing to import")
    if mine.state.get("imported"):
        raise HTTPException(409, "this account has already imported progress")
    _drop_paid_steps(db, mine, other)
    # the paid rounds move too, so cards come along
    db.execute(update(XpAward).where(XpAward.progress_id == other.id).values(progress_id=mine.id))
    inventory.move(db, other.id, mine.id)
    packs.move(db, other.id, mine.id)
    season.move(db, other.id, mine.id)
    battles.move(db, other.id, mine.id)
    if twice := rollcall.move(db, other.id, mine.id):
        other.state = other.state | {"xp": max(0, other.state["xp"] - twice)}
    accounts.adopt_open(db, other.id, user[0].id)
    starter = bool(mine.state.get("starter") or other.state.get("starter"))
    waiting = sorted({*mine.state.get("waiting", []), *other.state.get("waiting", [])})
    used = mine.state.get("used", {})
    for card, n in other.state.get("used", {}).items():
        used = used | {card: used.get(card, 0) + n}
    kept = {
        "training": mine.state.get("training", 0) + other.state.get("training", 0),
        "paid": rewards.merge_paid(mine.state.get("paid", {}), other.state.get("paid", {})),
    }
    for key in ("squad", "hand"):
        if chosen := mine.state.get(key) or other.state.get(key):
            kept[key] = chosen
    mine.state = (
        progress.merge(mine.state, other.state)
        | kept
        | {
            "imported": True,
            "starter": starter,
            "gifted": max(gifts.gifted(mine.state), gifts.gifted(other.state)),
            "unclaimed": sorted(
                {*mine.state.get("unclaimed", []), *other.state.get("unclaimed", [])}
            ),
            "waiting": waiting,
            "used": used,
        }
    )
    other.state = other.state | {"merged": True, "unclaimed": []}  # they moved
    out = snapshot(mine.state)
    db.commit()
    return out


@router.post("/gifts/claim", response_model=Snapshot, dependencies=[Depends(require("packs"))])
def claim_gifts(db: Db, user: User, x_player: Anon = None) -> Snapshot:
    """Level-up rewards, each paid once (R942). Nothing waiting is not an error."""
    row = _row(db, user, x_player)  # locked, so two claims cannot interleave
    gifts.claim(db, row, calendar.puzzle_date(clock.now()))
    out = snapshot(row.state)
    db.commit()
    return out
