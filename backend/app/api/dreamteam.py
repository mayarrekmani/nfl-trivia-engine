import random
import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User, require
from app.api.game import _locked, _playable
from app.config import settings
from app.db.models import Account, GameSession, Question, UserAnswer
from app.engine import clock, rounds
from app.engine import daily as calendar
from app.nfl import daily, dreamspin, pictures, players, wheel
from app.nfl import dreamteam as dt
from app.nfl.data import FIRST_SEASON
from app.nfl.names import normalize

router = APIRouter(prefix="/dreamteam", dependencies=[Depends(require("dreamteam"))])

MODE = "dream_team"
SECONDS = 180
Level = Literal["easy", "medium", "hard", "expert"]
SlotName = Literal["QB", "WR1", "WR2", "RB1", "RB2", "FLEX", "TE", "DEF"]
NEED = {"QB": "a quarterback", "WR": "a wide receiver", "RB": "a running back", "TE": "a tight end"}


class StartIn(BaseModel):
    constraint: Literal["all_time", "team", "theme", "decade", "college", "surprise"]
    theme: s.Clean | None = None
    timed: bool = False
    session_id: uuid.UUID | None = None
    difficulty: Level | None = None


class SlotOut(BaseModel):
    slot: SlotName
    positions: list[str]


class Wedge(BaseModel):
    tag: str
    group: str
    label: str
    full: str


class Wheel(BaseModel):
    wedges: list[Wedge]
    landed: int  # chosen by the server before the wheel moves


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
    picks: dict[str, s.PickRef]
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
    picks: dict[str, s.PickRef]


class Row(BaseModel):
    slot: SlotName
    name: str | None
    value: float
    share: int | None = None


class Result(BaseModel):
    percent: float
    grade: str | None = None
    points: int
    lineup: list[Row]
    optimal: list[Row]


@router.get("/options")
def options() -> dict[str, list[str]]:
    return {"themes": list(wheel.THEMES)}


def _lineup_session(db: Session, session_id: uuid.UUID | None, user: Account | None) -> GameSession:
    if session_id:
        sess = _playable(db, session_id, user)
        if sess.mode != MODE:
            raise HTTPException(422, "not a Dream Team session")
        return sess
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
    accounts.own(db, sess.id, user)
    return sess


def _picks(q: Question) -> dict[str, dict[str, Any]]:
    return dict(q.payload["picks"])


def _shown(db: Session, q: Question) -> dict[str, dict[str, Any]]:
    """The picks with their pictures."""
    picks = _picks(q)
    found = pictures.pictures(db, [v["player_id"] for v in picks.values()])
    return {slot: v | found[v["player_id"]] for slot, v in picks.items()}


@router.post("/start", response_model=LineupOut, status_code=201)
def start(body: StartIn, db: Db, user: User) -> LineupOut:
    sess = _lineup_session(db, body.session_id, user)
    level = (body.difficulty if settings.enabled("difficulty") else None) or "medium"
    if body.theme is not None and (body.constraint != "theme" or body.theme not in wheel.THEMES):
        raise HTTPException(422, "unknown theme")
    try:
        c = dt.choose(db, body.constraint, body.theme, level)
    except dt.NoValidConstraint:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    payload = {
        "public": {
            "prompt": f"Dream Team: {c['label']}",
            "difficulty": level,
        },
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


def _open(
    db: Session, challenge_id: uuid.UUID, user: Account | None, spin: bool = False
) -> Question:
    q = _locked(db, challenge_id, user)
    if q.mode != MODE or ("spin" in q.payload) != spin or rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    return q


@router.get("/search", response_model=list[s.PlayerHit])
def search(
    db: Db,
    user: User,
    challenge_id: uuid.UUID,
    slot: SlotName,
    q: Annotated[s.Clean, Query(min_length=3)],
) -> list[dict[str, Any]]:
    """Eligible players only, in name order, so the list says nothing about their value."""
    row = db.get(Question, challenge_id)
    if row is None or row.mode != MODE or row.session_id is None:
        raise HTTPException(404, "unknown challenge")
    if not accounts.may_play(db, row.session_id, user):
        raise HTTPException(404, "unknown challenge")
    # shortcut: the pool is recomputed for every suggestion (about 0.1 s), cache it if traffic grows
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
        rule = c["label"][0].lower() + c["label"][1:]  # team names keep their capitals
        return (
            None,
            f"That player does not fit: {rule}, with offense or defense stats.",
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
def pick(body: PickIn, db: Db, user: User) -> PickOut:
    if not (body.answer and body.answer.strip()) and not body.player_id:
        raise HTTPException(422, "answer or player_id is required")
    q = _open(db, body.challenge_id, user)
    p, reason = _judge(db, q, body)
    if p:
        picks = _picks(q) | {
            body.slot: {"player_id": p.player_id, "name": p.name, "position": p.group}
        }
        q.payload = q.payload | {"picks": picks}
    out = PickOut.model_validate({"ok": p is not None, "reason": reason, "picks": _shown(db, q)})
    db.commit()
    return out


@router.post("/finish", response_model=Result)
def finish(body: s.RevealIn, db: Db, user: User) -> Result:
    """Ends the round, once; later calls return the same result.

    No session score: the best lineup is shown here and the same rule can be played again, so
    points would be free on the second try.
    """
    q = _locked(db, body.challenge_id, user)
    if q.mode != MODE:
        db.rollback()
        raise HTTPException(404, "unknown challenge")
    if "result" not in q.payload:
        picks = {k: v["player_id"] for k, v in q.payload["picks"].items()}
        if "spin" in q.payload:
            result = _spin_score(db, q)
        else:
            c = q.payload["constraint"]
            result = dt.score(dt.pool(db, c, c["cutoff"]), picks)
        result["points"] = round(result["percent"])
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
    out = Result.model_validate(q.payload["result"])
    db.commit()
    return out


# Spin draft (flag `dreamspin`): the same lineup, with a new constraint before every pick.
SPIN_ON = [Depends(require("dreamspin"))]


class SpinIn(BaseModel):
    pack: Literal["team", "college", "decade", "theme", "letter", "mixed"] = "team"
    daily: bool = False
    session_id: uuid.UUID | None = None
    difficulty: Level | None = None
    double: bool = False  # a position wheel as well; today's draft has none


class SpinState(BaseModel):
    challenge_id: uuid.UUID
    session_id: uuid.UUID
    pack: str
    daily: bool
    constraint: Constraint | None  # null once all eight are filled
    wheel: Wheel | None
    slots: list[SlotOut]
    picks: dict[str, s.PickRef]
    respins: int
    double: bool = False
    slot: SlotName | None = None  # double spin: the only slot this pick may fill
    slot_wheel: Wheel | None = None


class SpinPickOut(SpinState):
    ok: bool
    reason: str | None = None
    value: float | None = None
    share: int | None = None  # of the best player that slot could have had here


def _state(db: Session, q: Question) -> dict[str, Any]:
    spin = q.payload["spin"]
    full = len(q.payload["picks"]) == len(dt.SLOTS)
    return {
        "challenge_id": q.id,
        "session_id": q.session_id,
        "pack": spin["pack"],
        "daily": spin["queue"] is not None,
        "constraint": None if full else q.payload["constraint"],
        "wheel": None if full else q.payload.get("wheel"),
        "slots": [{"slot": k, "positions": list(v)} for k, v in dt.SLOTS.items()],
        "picks": _shown(db, q),
        "respins": spin["respins"],
        "double": spin.get("double", False),
        "slot": None if full else q.payload.get("slot"),
        "slot_wheel": None if full else q.payload.get("slot_wheel"),
    }


def _advance(db: Session, q: Question) -> None:
    """Spins the next constraint; today's draft follows its fixed order."""
    spin = q.payload["spin"]
    if spin["queue"] is not None:
        team = spin["queue"][len(spin["spent"])]
        c, face = dreamspin.constraint(db, "team", team), dreamspin.team_wheel(db, team)
    else:
        open_slots = [k for k in dt.SLOTS if k not in q.payload["picks"]]
        used = {v["player_id"] for v in q.payload["picks"].values()}
        level = spin.get("difficulty", "medium")
        if spin.get("double"):
            c, face, extra = _double(db, spin, open_slots, used, level)
            q.payload = q.payload | extra
        else:
            c, face = dreamspin.spin(db, spin["pack"], open_slots, used, spin["spent"], level)
    q.payload = q.payload | {
        "constraint": c,
        "wheel": face,
        "spin": spin | {"spent": [*spin["spent"], f"{c['type']}:{c['value']}"]},
    }


def _double(
    db: Session, spin: dict[str, Any], open_slots: list[str], used: set[str], level: str
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """The position wheel first, then a rule someone at that position can meet."""
    for slot in random.sample(open_slots, len(open_slots)):
        try:
            c, face = dreamspin.spin(db, spin["pack"], [slot], used, spin["spent"], level)
        except dt.NoValidConstraint:
            continue
        return c, face, {"slot": slot, "slot_wheel": dreamspin.slot_wheel(slot)}
    raise dt.NoValidConstraint


@router.post("/spin/start", response_model=SpinState, status_code=201, dependencies=SPIN_ON)
def spin_start(body: SpinIn, db: Db, user: User) -> SpinState:
    sess = _lineup_session(db, body.session_id, user)
    level = (body.difficulty if settings.enabled("difficulty") else None) or "medium"
    queue = None
    if body.daily:
        queue = dreamspin.daily_queue(db, calendar.seed(daily.today(), "dreamspin"))
    payload = {
        "public": {"prompt": "Dream Team spin draft", "difficulty": level},
        "picks": {},
        "spin": {
            "pack": "team" if body.daily else body.pack,
            "queue": queue,
            "spent": [],
            "history": [],
            "respins": dreamspin.RESPINS,
            "difficulty": level,
            "double": body.double and not body.daily,
        },
        "round": {"max_attempts": None, "ends_on_correct": False},
    }
    q = rounds.new_question(db, sess, MODE, payload, {}, "single", SECONDS)
    try:
        _advance(db, q)
    except dt.NoValidConstraint:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    out = SpinState.model_validate(_state(db, q))
    db.commit()
    return out


@router.post("/spin/state", response_model=SpinState, dependencies=SPIN_ON)
def spin_state(body: s.RevealIn, db: Db, user: User) -> SpinState:
    """The draft on the table, for a page that reloaded (R925). A finished one is 409."""
    return SpinState.model_validate(_state(db, _open(db, body.challenge_id, user, spin=True)))


@router.post("/spin/respin", response_model=SpinState, dependencies=SPIN_ON)
def respin(body: s.RevealIn, db: Db, user: User) -> SpinState:
    q = _open(db, body.challenge_id, user, spin=True)
    spin = q.payload["spin"]
    if not spin["respins"] or len(q.payload["picks"]) == len(dt.SLOTS):
        db.rollback()
        raise HTTPException(409, "no re-spins left")
    q.payload = q.payload | {"spin": spin | {"respins": spin["respins"] - 1}}
    try:
        _advance(db, q)
    except dt.NoValidConstraint:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    out = SpinState.model_validate(_state(db, q))
    db.commit()
    return out


@router.post("/spin/pick", response_model=SpinPickOut, dependencies=SPIN_ON)
def spin_pick(body: PickIn, db: Db, user: User) -> SpinPickOut:
    if not (body.answer and body.answer.strip()) and not body.player_id:
        raise HTTPException(422, "answer or player_id is required")
    q = _open(db, body.challenge_id, user, spin=True)
    if body.slot in q.payload["picks"]:
        db.rollback()
        raise HTTPException(409, "that slot is already filled")
    c = q.payload["constraint"]
    only = q.payload.get("slot")
    if only and body.slot != only:
        db.rollback()
        raise HTTPException(409, f"this spin is for {only}")
    p, reason = _judge(db, q, body)
    value = share = None
    if p:
        groups = dt.SLOTS[body.slot]
        top = max(x.value for x in dt.pool(db, c, c["cutoff"]).values() if x.group in groups)
        value, share = round(p.value, 1), round(100 * p.value / top)
        spin = q.payload["spin"]
        picks = _picks(q) | {
            body.slot: {"player_id": p.player_id, "name": p.name, "position": p.group}
        }
        history = [*spin["history"], {"slot": body.slot, "constraint": c}]
        q.payload = q.payload | {"picks": picks, "spin": spin | {"history": history}}
        if len(picks) < len(dt.SLOTS):
            try:
                _advance(db, q)
            except dt.NoValidConstraint:
                db.rollback()
                raise HTTPException(409, "no_valid_combination") from None
    out = SpinPickOut.model_validate(
        _state(db, q) | {"ok": p is not None, "reason": reason, "value": value, "share": share}
    )
    db.commit()
    return out


def _spin_score(db: Session, q: Question) -> dict[str, Any]:
    """Against the best lineup from the constraints actually played; unfilled picks score 0."""
    spin = q.payload["spin"]
    played = [h["constraint"] for h in spin["history"]]
    if len(played) < len(dt.SLOTS):
        played.append(q.payload["constraint"])
    pools = [dt.pool(db, c, c["cutoff"]) for c in played]
    if spin.get("double"):
        slots = [h["slot"] for h in spin["history"]]
        if len(played) > len(slots):
            slots.append(q.payload["slot"])
        ideal = dreamspin.best_fixed(list(zip(slots, pools, strict=True)))
    else:
        ideal = dreamspin.best(pools)
    lineup, mine = [], 0.0
    by_slot = {h["slot"]: (h["constraint"], pools[i]) for i, h in enumerate(spin["history"])}
    for slot in dt.SLOTS:
        pick = q.payload["picks"].get(slot)
        p = by_slot[slot][1].get(pick["player_id"]) if pick and slot in by_slot else None
        mine += p.value if p else 0
        lineup.append(
            {"slot": slot, "name": p.name if p else None, "value": round(p.value, 1) if p else 0}
        )
    total = sum(c.value for _, c in ideal)
    percent = min(100.0, round(100 * mine / total, 1)) if total else 0.0
    order = list(dt.SLOTS)
    return {
        "percent": percent,
        "grade": dreamspin.grade(percent),
        "lineup": lineup,
        "optimal": [
            {"slot": slot, "name": c.name, "value": round(c.value, 1)}
            for slot, c in sorted(ideal, key=lambda x: order.index(x[0]))
        ],
    }
