import random
import uuid
from collections.abc import Callable
from typing import Annotated, Any, get_args

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import inspect
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User
from app.config import settings
from app.db.models import Account, GameSession, Player, Question, QuestionReport
from app.engine import clock, rounds, surprise
from app.engine.scoring import BASE, MULTIPLIER, endless_multiplier
from app.nfl import categories, daily, detective, generation, milestones, validation
from app.nfl.data import FIRST_SEASON, info

router = APIRouter(prefix="/game")

MESSAGES = {
    "correct": "Correct.",
    "incorrect": "Not an eligible answer.",
    "duplicate": "Already accepted.",
    "unknown_player": "No player goes by that name.",
    "expired": "Time is up.",
}


def _resolve(db: Session, base: dict[str, Any], over: s.SettingsIn) -> dict[str, Any]:
    """Defaults, then stored settings, then request overrides; invalid values are 422."""
    i = info(db)
    st: dict[str, Any] = {
        "difficulty": "medium", "round_type": "single", "time_limit_seconds": 60,
        "include_postseason": False, "season_range": [FIRST_SEASON, i.cutoff],
        "randomize_team": True, "player_status": "any",
    } | base | over.model_dump(exclude_none=True)  # fmt: skip
    if "mode" not in st:
        raise HTTPException(422, "mode is required")
    if st["mode"] == "random_generator" and not categories.NFL_ROULETTE:
        raise HTTPException(422, "this mode has been retired")
    start, end = st["season_range"]
    if not FIRST_SEASON <= start <= end <= max(i.seasons[-1:] or [i.cutoff]):
        raise HTTPException(422, "season_range is outside the loaded seasons")
    st["season_range"] = [start, end]
    if st["mode"] == "player_identification" and st["round_type"] != "timed":
        st["round_type"] = "single"
    return st


def _challenge(db: Session, q: Question) -> s.Challenge:
    assert q.session_id is not None and q.started_at is not None
    return s.Challenge.model_validate(
        q.payload["public"]
        | {
            "challenge_id": q.id,
            "session_id": q.session_id,
            "created_at": q.created_at,
            "starts_at": q.started_at,
            "ends_at": q.ends_at,
            "server_now": clock.now(),
            "attempts_left": rounds.attempts_left(db, q),
        }  # fmt: skip
    )


def _stats(db: Session, session_id: uuid.UUID) -> s.StatsOut:
    st = rounds.stats_of(db, session_id)
    return s.StatsOut(
        score=st.score, streak=st.streak, best_streak=st.best_streak, correct=st.correct,
        attempts=st.attempts,
    )  # fmt: skip


def _session(db: Session, session_id: uuid.UUID) -> GameSession:
    sess = db.get(GameSession, session_id)
    if sess is None:
        raise HTTPException(404, "unknown session")
    return sess


def _playable(db: Session, session_id: uuid.UUID, user: Account | None) -> GameSession:
    """A session this request may add rounds to; 404 makes the browser start a fresh one."""
    sess = _session(db, session_id)
    if not accounts.may_play(db, sess.id, user):
        raise HTTPException(404, "unknown session")
    return sess


def _round(
    db: Session, sess: GameSession, key: Any, ahead: bool, make: Callable[[], Question]
) -> s.Challenge | Response:
    """Hands out a new round, or with `ahead` prepares it and sends nothing about it (R620)."""
    q = rounds.open_round(db, sess.id)
    waiting = q is not None and q.payload.get("ahead") == key
    try:
        if ahead:  # never ends a round the player is still looking at
            if not waiting and (q is None or "ahead" in q.payload or rounds.is_over(q)):
                q = make()
                q.payload = q.payload | {"ahead": key}
            db.commit()
            return Response(status_code=204)
        if waiting:
            assert q is not None
            rounds.show_prepared(q)
        else:
            q = make()
    except generation.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    db.commit()
    return _challenge(db, q)


def _roulette_mix(db: Session, st: dict[str, Any]) -> bool:
    """Whether this roulette round may be a single-season milestone instead (R621)."""
    return (
        st["mode"] == "statistical_roulette"
        and settings.enabled("challenges2")
        and st["round_type"] == "single"
        and not st["include_postseason"]
        and st["season_range"] == [FIRST_SEASON, info(db).cutoff]
        and random.random() < settings.milestone_chance
    )


def _generate(
    db: Session,
    sess: GameSession,
    over: s.SettingsIn,
    keep: dict[str, Any],
    avoid: dict[str, Any],
    ahead: bool = False,
) -> s.Challenge | Response:
    if sess.mode not in get_args(s.Mode):
        raise HTTPException(422, "this session belongs to another mode")
    st = _resolve(db, sess.settings, over)

    def make() -> Question:
        kinds = None
        if not keep and not avoid and _roulette_mix(db, st):
            level = st["difficulty"]
            level = random.choice(milestones.TIERS) if level == "random" else level
            q = milestones.new_round(db, sess, level)
            kinds = ("double",)  # it has no timer
        else:
            q = generation.generate(db, sess, st, keep, avoid)
        if settings.enabled("arcade"):
            surprise.maybe(db, q, kinds)
        return q

    return _round(db, sess, {"st": st, "keep": keep, "avoid": avoid}, ahead, make)


@router.post("/session", response_model=s.SessionOut, status_code=201)
def create_session(body: s.SettingsIn, db: Db, user: User) -> s.SessionOut:
    if body.mode is None:
        raise HTTPException(422, "mode is required")
    st = _resolve(db, {}, body)
    sess = rounds.create_session(db, st["mode"], st)
    accounts.own(db, sess.id, user)
    db.commit()
    return s.SessionOut(session_id=sess.id, settings=s.SettingsOut(**st), stats=_stats(db, sess.id))


@router.get("/session/{session_id}", response_model=s.SessionDetail)
def get_session_detail(session_id: uuid.UUID, db: Db, user: User) -> s.SessionDetail:
    sess = _playable(db, session_id, user)
    return s.SessionDetail(
        session_id=sess.id,
        settings=s.SettingsOut(**sess.settings),
        stats=_stats(db, sess.id),
        history=[
            s.HistoryRound.model_validate(
                h | {"answers": [dict(submitted=a, result=r, points=p) for a, r, p in h["answers"]]}
            )
            for h in rounds.history(db, sess.id)
        ],
    )


@router.post("/generate", response_model=s.Challenge, status_code=201)
def generate(body: s.GenerateIn, db: Db, user: User) -> s.Challenge | Response:
    over = s.SettingsIn.model_validate(body.model_dump(include=set(s.SettingsIn.model_fields)))
    if body.session_id:
        sess = _playable(db, body.session_id, user)
    else:
        if body.mode is None:
            raise HTTPException(422, "mode is required")
        st = _resolve(db, {}, over)
        sess = rounds.create_session(db, st["mode"], st)
        accounts.own(db, sess.id, user)
        over = s.SettingsIn()
    return _generate(
        db,
        sess,
        over,
        body.keep.model_dump(exclude_none=True),
        body.avoid.model_dump(exclude_none=True),
        body.ahead,
    )


@router.post("/next", response_model=s.Challenge, status_code=201)
def next_challenge(body: s.NextIn, db: Db, user: User) -> s.Challenge | Response:
    return _generate(db, _playable(db, body.session_id, user), s.SettingsIn(), {}, {})


def _locked(db: Session, challenge_id: uuid.UUID, user: Account | None) -> Question:
    """A round of the caller's own; anyone else gets the same 404 as for a made-up id."""
    q = rounds.lock_question(db, challenge_id)
    if q is None or q.session_id is None or not accounts.may_play(db, q.session_id, user):
        db.rollback()
        raise HTTPException(404, "unknown challenge")
    return q


def _answerable(db: Session, challenge_id: uuid.UUID, user: Account | None) -> Question:
    """A locked round that takes single answers; other modes have their own endpoints."""
    q = _locked(db, challenge_id, user)
    if q.mode not in (
        *get_args(s.Mode),
        "career_detective",
        "grid_cell",
        "connections",
        "milestone",
    ):
        db.rollback()
        raise HTTPException(422, "this round belongs to another mode")
    return q


def _reveal(db: Session, q: Question) -> s.Reveal:
    """Computed once when the round ends and stored, so a data refresh never changes it."""
    if "reveal" not in q.payload:
        built = s.Reveal.model_validate(validation.reveal(db, q))
        q.payload = q.payload | {"reveal": built.model_dump(mode="json")}
    return s.Reveal.model_validate(q.payload["reveal"])


def _worth(db: Session, q: Question) -> int | None:
    """What a correct answer is worth now, for rounds with their own scoring."""
    assert q.session_id is not None
    difficulty = q.payload["public"]["difficulty"]
    base = None
    if q.mode == "career_detective":
        clues = len(q.payload["public"]["clues"])
        base = detective.points(MULTIPLIER[difficulty], clues, rounds.incorrect_count(db, q))
    sess = _session(db, q.session_id)
    if sess.mode == "daily" and daily.step_of(q) is not None:  # the run counts its own streak
        streak = daily.streak_before(db, sess, q)
    elif sess.mode == "endless":
        streak = rounds.stats_of(db, q.session_id).streak
    else:
        return base
    return round((base or BASE * MULTIPLIER[difficulty]) * endless_multiplier(streak))


@router.post("/validate", response_model=s.ValidateOut)
def validate(body: s.ValidateIn, db: Db, user: User) -> s.ValidateOut:
    q = _answerable(db, body.challenge_id, user)
    assert q.session_id is not None
    if q.revealed_at is not None:
        db.rollback()
        raise HTTPException(409, "round already over")
    if rounds.expired(q):
        rounds.end_round(db, q)
        result, points, out = "expired", 0, rounds.Outcome("expired")
    else:
        result, points, out, _ = rounds.submit(
            db, q, body.answer or body.player_id or "",
            lambda acc: validation.evaluate(db, q, body.answer, body.player_id, acc),
            _worth(db, q),
        )  # fmt: skip
    over = rounds.is_over(q)
    named = db.get(Player, out.player_id) if out.player_id else None
    resp = s.ValidateOut(
        result=result,  # type: ignore[arg-type]
        message=MESSAGES[result],
        points=points,
        stats=_stats(db, q.session_id),
        attempts_left=rounds.attempts_left(db, q),
        round_over=over,
        player=s.PlayerRef(
            player_id=named.player_id, name=named.display_name, position=named.position_group
        )
        if named
        else None,
        value=out.info.get("value"),
        played_for_team=out.info.get("played_for_team"),
        reveal=_reveal(db, q) if over else None,
    )
    db.commit()
    return resp


@router.post("/report", status_code=204)
def report(body: s.ReportIn, db: Db, user: User) -> None:
    """Flag a question of your own. Sending it again changes nothing."""
    q = _locked(db, body.challenge_id, user)
    if not inspect(db.connection()).has_table(QuestionReport.__tablename__):  # not migrated yet
        db.rollback()
        raise HTTPException(503, "reports are not open yet")
    row = insert(QuestionReport).values(question_id=q.id, reason=body.reason)
    db.execute(row.on_conflict_do_nothing())
    db.commit()


@router.post("/reveal", response_model=s.Reveal)
def reveal(body: s.RevealIn, db: Db, user: User) -> s.Reveal:
    q = _answerable(db, body.challenge_id, user)
    rounds.end_round(db, q)
    out = _reveal(db, q)
    db.commit()
    return out


board = APIRouter()


@board.get("/leaderboard", response_model=list[s.LeaderEntry])
def leaderboard(db: Db, limit: Annotated[int, Query(ge=1, le=100)] = 10) -> list[s.LeaderEntry]:
    return [
        s.LeaderEntry(
            rank=n, mode=sess.mode, score=st.score, best_streak=st.best_streak,
            correct=st.correct, attempts=st.attempts, created_at=sess.created_at,
        )
        for n, (sess, st) in enumerate(rounds.leaderboard(db, limit), 1)
    ]  # fmt: skip
