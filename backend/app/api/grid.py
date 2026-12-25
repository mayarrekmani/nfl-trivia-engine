import random
import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.accounts import boards
from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User, require
from app.api.game import _locked, _playable, _stats
from app.config import settings
from app.db.models import Account, Player, Question, UserAnswer
from app.engine import clock, rounds
from app.nfl import daily, pictures, players
from app.nfl import grid as g
from app.nfl.data import FIRST_SEASON, info

router = APIRouter(prefix="/grid", dependencies=[Depends(require("grid"))])

MODE = "grid"
Index = Annotated[int, Field(ge=0, le=2)]


class StartIn(BaseModel):
    session_id: uuid.UUID | None = None
    daily: bool = False  # today's shared grid instead of a new one
    difficulty: Literal["easy", "medium", "hard", "expert"] | None = None


class Label(BaseModel):
    kind: str
    label: str
    value: str
    color: str | None = None  # of the crest drawn for a team or college
    color2: str | None = None


class Cell(BaseModel):
    row: int
    col: int
    player_id: str | None = None
    name: str | None = None
    points: int = 0
    eligible: int | None = None  # shown once the cell is filled or the round is over
    examples: list[str] | None = None  # after the round, for empty cells
    picture: str | None = None
    credit: str | None = None
    credit_url: str | None = None


class GridOut(BaseModel):
    challenge_id: uuid.UUID
    session_id: uuid.UUID
    rows: list[Label]
    cols: list[Label]
    cutoff: int
    cells: list[Cell]
    guesses_left: int
    over: bool
    stats: s.StatsOut


class GuessIn(BaseModel):
    challenge_id: uuid.UUID
    row: Index
    col: Index
    answer: s.Clean | None = None
    player_id: Annotated[s.Clean, Field(max_length=40)] | None = None


class GuessOut(GridOut):
    result: str  # correct | incorrect | rejected
    message: str


def _view(db: Session, q: Question) -> dict[str, Any]:
    assert q.session_id is not None
    grid, filled = q.payload["grid"], q.payload["cells"]
    over = rounds.is_over(q)
    seen = pictures.pictures(db, [c["player_id"] for c in filled.values()])

    def header(c: dict[str, Any]) -> dict[str, Any]:
        first, second = g.crest_colors(db, c["kind"], c["value"])
        return c | {"color": first, "color2": second}

    cells = []
    for r in range(3):
        for c in range(3):
            got = filled.get(f"{r},{c}")
            cell: dict[str, Any] = {"row": r, "col": c} | (got or {})
            if got:
                cell |= seen[got["player_id"]]
            if got or over:
                cell["eligible"] = grid["counts"][r][c]
            if over and not got:
                cell["examples"] = q.payload["examples"][f"{r},{c}"]
            cells.append(cell)
    return {
        "challenge_id": q.id, "session_id": q.session_id,
        "rows": [header(c) for c in grid["rows"]],
        "cols": [header(c) for c in grid["cols"]], "cutoff": grid["cutoff"], "cells": cells,
        "guesses_left": g.GUESSES - q.payload["used"], "over": over,
        "stats": _stats(db, q.session_id),
    }  # fmt: skip


def _end(db: Session, q: Question) -> None:
    if "examples" not in q.payload:
        empty = [(r, c) for r in range(3) for c in range(3) if f"{r},{c}" not in q.payload["cells"]]
        q.payload = q.payload | {"examples": g.examples(db, q.payload["grid"], empty)}
    q.revealed_at = q.revealed_at or clock.now()


@router.post("/start", response_model=GridOut, status_code=201)
def start(body: StartIn, db: Db, user: User) -> GridOut:
    if user and body.daily and settings.enabled("daily"):  # one daily grid per account
        boards.lock(db, user.id)
        mine = boards.daily_session(db, user.id, MODE)
        body.session_id = mine.id if mine else None
    if body.session_id:
        sess = _playable(db, body.session_id, user)
        if sess.mode != MODE:
            raise HTTPException(422, "not a Grid session")
    else:
        sess = rounds.create_session(
            db,
            MODE,
            {
                "mode": MODE,
                "difficulty": "medium",
                "round_type": "unlimited",
                "time_limit_seconds": 60,
                "include_postseason": False,
                "season_range": [FIRST_SEASON, FIRST_SEASON],
                "randomize_team": True,
                "player_status": "any",
            },  # fmt: skip
        )
        accounts.own(db, sess.id, user)
    if body.daily and not settings.enabled("daily"):
        raise HTTPException(404, "not found")
    level = (body.difficulty if settings.enabled("difficulty") else None) or "medium"
    try:
        if body.daily:
            day = daily.today()
            if old := daily.existing(db, sess, day, "grid"):
                return GridOut.model_validate(_view(db, old))
            grid = daily.grid_of(db, day)
        else:
            day, grid = None, g.build(db, info(db).cutoff, random.Random(), level)
    except g.NoValidGrid:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    payload = {
        "public": {"prompt": "Grid", "difficulty": "medium" if day else level},
        "grid": grid,
        **({"daily": {"day": day.isoformat(), "slot": "grid"}} if day else {}),
        "cells": {},
        "used": 0,
        "round": {"max_attempts": None, "ends_on_correct": False},
    }
    q = rounds.new_question(db, sess, MODE, payload, {"cutoff": grid["cutoff"]}, "unlimited", 0)
    out = GridOut.model_validate(_view(db, q))
    db.commit()
    return out


def _grid_round(db: Session, challenge_id: uuid.UUID, user: Account | None) -> Question:
    q = _locked(db, challenge_id, user)
    if q.mode != MODE:
        db.rollback()
        raise HTTPException(404, "unknown challenge")
    return q


@router.post("/state", response_model=GridOut)
def state(body: s.RevealIn, db: Db, user: User) -> GridOut:
    """The grid on the table, for a page that reloaded (R925)."""
    q = _grid_round(db, body.challenge_id, user)
    if rounds.is_over(q):
        _end(db, q)  # as in /finish: a newer round may have closed it without examples
    out = GridOut.model_validate(_view(db, q))
    db.commit()
    return out


@router.post("/guess", response_model=GuessOut)
def guess(body: GuessIn, db: Db, user: User) -> GuessOut:
    if not (body.answer and body.answer.strip()) and not body.player_id:
        raise HTTPException(422, "answer or player_id is required")
    q = _grid_round(db, body.challenge_id, user)
    if rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    assert q.session_id is not None
    key, cells = f"{body.row},{body.col}", q.payload["cells"]
    ids = players.resolve(db, body.answer, body.player_id)
    used = {c["player_id"] for c in cells.values()}

    def reply(result: str, message: str) -> GuessOut:
        out = GuessOut.model_validate(_view(db, q) | {"result": result, "message": message})
        db.commit()
        return out

    if key in cells:
        return reply("rejected", "That square is already filled.")
    if not ids:
        return reply("rejected", "No player goes by that name. No guess used.")
    if all(i in used for i in ids):
        return reply("rejected", "That player is already on the grid. No guess used.")

    tried = f"{key},{ids[0]}"
    if tried in q.payload.get("wrong", []):  # a resent request costs nothing
        return reply("incorrect", "That player does not meet both.")

    grid = q.payload["grid"]
    want = g.keys_of(grid, body.row, body.col)
    member = g.memberships(db, grid["cutoff"], ids)
    fits = [i for i in ids if i not in used and want <= member.get(i, set())]
    st = rounds.stats_of(db, q.session_id, lock=True)
    st.attempts += 1
    pid, points = (fits[0] if fits else ids[0]), 0
    if fits:
        points = g.points(grid["counts"][body.row][body.col])
        st.score += points
        st.correct += 1
        name = db.get_one(Player, pid).display_name
        cells = cells | {key: {"player_id": pid, "name": name, "points": points}}
    db.add(
        UserAnswer(
            question_id=q.id,
            submitted=body.answer or pid,
            player_id=pid,
            result="correct" if fits else "incorrect",
            points=points,
            created_at=clock.now(),
        )
    )
    wrong = q.payload.get("wrong", []) + ([] if fits else [tried])
    q.payload = q.payload | {"cells": cells, "used": q.payload["used"] + 1, "wrong": wrong}
    if q.payload["used"] >= g.GUESSES or len(cells) == 9:
        _end(db, q)
    db.flush()
    if fits:
        return reply("correct", f"Correct. +{points}.")
    return reply("incorrect", "That player does not meet both.")


@router.post("/finish", response_model=GridOut)
def finish(body: s.RevealIn, db: Db, user: User) -> GridOut:
    q = _grid_round(db, body.challenge_id, user)
    _end(db, q)  # also a grid that a newer round closed: it has no examples yet
    out = GridOut.model_validate(_view(db, q))
    db.commit()
    return out
