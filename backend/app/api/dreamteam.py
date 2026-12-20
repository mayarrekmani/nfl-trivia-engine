import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api.deps import Db, require
from app.api.game import _locked, _session
from app.db.models import Question, UserAnswer
from app.engine import clock, rounds
from app.nfl import dreamteam as dt
from app.nfl import players
from app.nfl.data import FIRST_SEASON
from app.nfl.names import normalize

router = APIRouter(prefix="/dreamteam", dependencies=[Depends(require("dreamteam"))])

MODE = "dream_team"
SECONDS = 180
SlotName = Literal["QB", "WR1", "WR2", "RB1", "RB2", "FLEX", "TE", "DEF"]
NEED = {"QB": "a quarterback", "WR": "a wide receiver", "RB": "a running back", "TE": "a tight end"}


class StartIn(BaseModel):
    constraint: Literal["all_time", "team", "theme", "decade", "college", "surprise"]
    theme: s.Clean | None = None
    timed: bool = False
    session_id: uuid.UUID | None = None


class SlotOut(BaseModel):
    slot: SlotName
    positions: list[str]


class Constraint(BaseModel):
    type: str
    value: str
    label: str
    cutoff: int


class LineupOut(BaseModel):
    challenge_id: uuid.UUID
    session_id: uuid.UUID
    constraint: Constraint
    slots: list[SlotOut]
    picks: dict[str, s.PlayerRef]
    ends_at: Any = None
    server_now: Any = None


class PickIn(BaseModel):
    challenge_id: uuid.UUID
    slot: SlotName
    answer: s.Clean | None = None
    player_id: Annotated[str, s.Field(max_length=40)] | None = None


class PickOut(BaseModel):
    ok: bool
    reason: str | None = None
    picks: dict[str, s.PlayerRef]


class Row(BaseModel):
    slot: SlotName
    name: str | None
    value: float
    share: int | None = None


class Result(BaseModel):
    percent: float
    points: int
    lineup: list[Row]
    optimal: list[Row]
    stats: s.StatsOut | None = None


@router.get("/options")
def options() -> dict[str, list[str]]:
    return {"themes": list(dt.THEMES)}


def _picks(q: Question) -> dict[str, dict[str, Any]]:
    return dict(q.payload["picks"])


@router.post("/start", response_model=LineupOut, status_code=201)
def start(body: StartIn, db: Db) -> LineupOut:
    if body.session_id:
        sess = _session(db, body.session_id)
        if sess.mode != MODE:
            raise HTTPException(422, "not a Dream Team session")
    else:
        # the shared settings shape, so history can show the session
        sess = rounds.create_session(
            db,
            MODE,
            {
                "mode": MODE,
                "difficulty": "medium",
                "round_type": "single",
                "time_limit_seconds": SECONDS,
                "include_postseason": False,
                "season_range": [FIRST_SEASON, FIRST_SEASON],
                "randomize_team": True,
                "player_status": "any",
            },  # fmt: skip
        )
    if body.theme is not None and (body.constraint != "theme" or body.theme not in dt.THEMES):
        raise HTTPException(422, "unknown theme")
    try:
        c = dt.choose(db, body.constraint, body.theme)
    except dt.NoValidConstraint:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    payload = {
        "public": {"prompt": f"Dream Team: {c['label']}", "difficulty": "medium"},
        "constraint": c,
        "picks": {},
        "round": {"max_attempts": None, "ends_on_correct": False},
    }
    kind = "timed" if body.timed else "single"
    q = rounds.new_question(db, sess, MODE, payload, {"cutoff": c["cutoff"]}, kind, SECONDS)
    db.commit()
    return LineupOut.model_validate(
        {
            "challenge_id": q.id,
            "session_id": sess.id,
            "constraint": c,
            "slots": [{"slot": k, "positions": list(v)} for k, v in dt.SLOTS.items()],
            "picks": {},
            "ends_at": q.ends_at,
            "server_now": clock.now(),
        }
    )


def _open(db: Session, challenge_id: uuid.UUID) -> Question:
    q = _locked(db, challenge_id)
    if q.mode != MODE or rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    return q


@router.get("/search", response_model=list[s.PlayerHit])
def search(
    db: Db,
    challenge_id: uuid.UUID,
    slot: SlotName,
    q: Annotated[s.Clean, Query(min_length=3)],
) -> list[dict[str, Any]]:
    """Eligible players only, in name order, so the list says nothing about their value."""
    row = db.get(Question, challenge_id)
    if row is None or row.mode != MODE:
        raise HTTPException(404, "unknown challenge")
    eligible = dt.pool(db, row.payload["constraint"], row.payload["constraint"]["cutoff"])
    n = normalize(q)
    hits = sorted(
        (
            p
            for p in eligible.values()
            if p.group in dt.SLOTS[slot] and f" {n}" in f" {normalize(p.name)}"
        ),
        key=lambda p: (p.name, p.player_id),
    )[:8]
    return [
        {"player_id": p.player_id, "name": p.name, "position": p.group,
         "first_season": None, "last_season": p.last_season}
        for p in hits
    ]  # fmt: skip


def _judge(db: Session, q: Question, body: PickIn) -> tuple[dt.Candidate | None, str | None]:
    ids = players.resolve(db, body.answer, body.player_id)
    if not ids:
        return None, "No player goes by that name."
    c = q.payload["constraint"]
    eligible = dt.pool(db, c, c["cutoff"])
    fits = [eligible[i] for i in ids if i in eligible]
    if not fits:
        return (
            None,
            f"That player does not fit: {c['label'].lower()}, with offense or defense stats.",
        )
    groups = dt.SLOTS[body.slot]
    fits = [p for p in fits if p.group in groups]
    if not fits:
        want = NEED.get(groups[0]) if len(groups) == 1 else None
        want = want or ("a defensive player" if body.slot == "DEF" else "an RB, WR or TE")
        return None, f"{body.slot} needs {want}."
    used = {v["player_id"] for k, v in q.payload["picks"].items() if k != body.slot}
    free = [p for p in fits if p.player_id not in used]
    if not free:
        return None, "That player is already in your lineup."
    return max(free, key=lambda p: (p.last_season, p.player_id)), None


@router.post("/pick", response_model=PickOut)
def pick(body: PickIn, db: Db) -> PickOut:
    if not (body.answer and body.answer.strip()) and not body.player_id:
        raise HTTPException(422, "answer or player_id is required")
    q = _open(db, body.challenge_id)
    p, reason = _judge(db, q, body)
    if p:
        picks = _picks(q) | {
            body.slot: {"player_id": p.player_id, "name": p.name, "position": p.group}
        }
        q.payload = q.payload | {"picks": picks}
    out = PickOut.model_validate({"ok": p is not None, "reason": reason, "picks": _picks(q)})
    db.commit()
    return out


@router.post("/finish", response_model=Result)
def finish(body: s.RevealIn, db: Db) -> Result:
    """Ends the round, once; later calls return the same result."""
    q = _locked(db, body.challenge_id)
    if q.mode != MODE:
        db.rollback()
        raise HTTPException(404, "unknown challenge")
    assert q.session_id is not None
    if "result" not in q.payload:
        c = q.payload["constraint"]
        picks = {k: v["player_id"] for k, v in q.payload["picks"].items()}
        result = dt.score(dt.pool(db, c, c["cutoff"]), picks)
        result["points"] = round(result["percent"])
        st = rounds.stats_of(db, q.session_id, lock=True)
        st.score += result["points"]
        st.attempts += 1
        st.correct += result["percent"] == 100
        # one answer row per pick, so history lists the lineup
        db.execute(delete(UserAnswer).where(UserAnswer.question_id == q.id))
        for row in result["lineup"]:
            if row["name"]:
                db.add(
                    UserAnswer(
                        question_id=q.id,
                        submitted=f"{row['slot']}: {row['name']}",
                        player_id=picks[row["slot"]],
                        result="correct",
                        points=0,
                        created_at=clock.now(),
                    )
                )
        q.revealed_at = q.revealed_at or clock.now()
        q.payload = q.payload | {"result": result}
    st = rounds.stats_of(db, q.session_id)
    stats = s.StatsOut(
        score=st.score, streak=st.streak, best_streak=st.best_streak, correct=st.correct,
        attempts=st.attempts,
    )  # fmt: skip
    out = Result.model_validate(q.payload["result"] | {"stats": stats})
    db.commit()
    return out
