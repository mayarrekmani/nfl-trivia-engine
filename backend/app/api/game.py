import uuid
from typing import Annotated, Any, get_args

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User
from app.config import settings
from app.db.models import Account, GameSession, Player, Question
from app.engine import clock, rounds, surprise
from app.engine.scoring import BASE, MULTIPLIER, endless_multiplier
from app.nfl import detective, generation, photo, validation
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
        | _hidden_photo(q)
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


def _hidden_photo(q: Question) -> dict[str, str]:
    """In a progressive round the browser gets our address for the picture, not the source's."""
    if not q.payload.get("photo"):
        return {}
    return {"headshot_url": f"/game/photo/{q.id}"}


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
    if settings.enabled("accounts") and not accounts.may_play(db, sess.id, user):
        raise HTTPException(404, "unknown session")
    return sess


def _generate(
    db: Session,
    sess: GameSession,
    over: s.SettingsIn,
    keep: dict[str, Any],
    avoid: dict[str, Any],
) -> s.Challenge:
    if sess.mode not in get_args(s.Mode):
        raise HTTPException(422, "this session belongs to another mode")
    st = _resolve(db, sess.settings, over)
    try:
        q = generation.generate(db, sess, st, keep, avoid)
    except generation.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    if settings.enabled("arcade"):
        surprise.maybe(db, q)
    db.commit()
    return _challenge(db, q)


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
def get_session_detail(session_id: uuid.UUID, db: Db) -> s.SessionDetail:
    sess = _session(db, session_id)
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
def generate(body: s.GenerateIn, db: Db, user: User) -> s.Challenge:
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
    )


@router.post("/next", response_model=s.Challenge, status_code=201)
def next_challenge(body: s.NextIn, db: Db, user: User) -> s.Challenge:
    return _generate(db, _playable(db, body.session_id, user), s.SettingsIn(), {}, {})


def _locked(db: Session, challenge_id: uuid.UUID) -> Question:
    q = rounds.lock_question(db, challenge_id)
    if q is None:
        db.rollback()
        raise HTTPException(404, "unknown challenge")
    return q


def _answerable(db: Session, challenge_id: uuid.UUID) -> Question:
    """A locked round that takes single answers; other modes have their own endpoints."""
    q = _locked(db, challenge_id)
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
    if _session(db, q.session_id).mode != "endless":
        return base
    streak = rounds.stats_of(db, q.session_id).streak
    return round((base or BASE * MULTIPLIER[difficulty]) * endless_multiplier(streak))


def _share(db: Session, q: Question) -> float:
    """A progressive round loses points as the picture sharpens."""
    if not q.payload.get("photo"):
        return 1.0
    return photo.WORTH[min(rounds.incorrect_count(db, q), len(photo.WORTH) - 1)]


@router.get("/photo/{challenge_id}", response_class=Response)
def hidden_photo(challenge_id: uuid.UUID, db: Db) -> Response:
    """The degraded picture for the wrong guesses so far; the request cannot ask for more."""
    q = db.get(Question, challenge_id)
    if q is None or not q.payload.get("photo") or rounds.is_over(q):
        raise HTTPException(404, "no photo")
    url = db.scalar(
        select(Player.headshot_url).where(Player.player_id == q.payload["target_player_id"])
    )
    wrong = rounds.incorrect_count(db, q)
    db.close()  # a slow image host must not hold a pooled connection
    try:
        data = photo.degrade(photo.fetch(url or ""), wrong)
    except OSError:
        raise HTTPException(502, "the photo could not be loaded") from None
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.post("/validate", response_model=s.ValidateOut)
def validate(body: s.ValidateIn, db: Db) -> s.ValidateOut:
    q = _answerable(db, body.challenge_id)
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
            _share(db, q),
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


@router.post("/reveal", response_model=s.Reveal)
def reveal(body: s.RevealIn, db: Db) -> s.Reveal:
    q = _answerable(db, body.challenge_id)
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
