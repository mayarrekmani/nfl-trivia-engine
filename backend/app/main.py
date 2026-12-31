from pathlib import Path
from typing import Annotated

from alembic.script import ScriptDirectory
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.accounts.caller import Caller
from app.api import (
    accounts,
    avatar,
    battles,
    cards,
    connections,
    daily,
    detective,
    dreamteam,
    endless,
    game,
    grid,
    packs,
    progress,
    quests,
    reference,
    rollcall,
    season,
    squad,
    today,
    ultimate,
    upgrades,
)
from app.config import APP_NAME, APP_VERSION, settings
from app.db.session import get_session
from app.limits import RateLimit

MIGRATION_HEAD = ScriptDirectory(str(Path(__file__).parents[1] / "migrations")).get_current_head()

app = FastAPI(title=APP_NAME, version=APP_VERSION)
app.add_middleware(Caller)
app.add_middleware(RateLimit)  # inside CORS, so the browser can read a refusal
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],  # no credentials: cookies only travel through the website
)
app.include_router(reference.router)
app.include_router(rollcall.router)
app.include_router(game.router)
app.include_router(game.board)
app.include_router(detective.router)
app.include_router(dreamteam.router)
app.include_router(grid.router)
app.include_router(daily.router)
app.include_router(daily.share)
app.include_router(today.router)
app.include_router(accounts.router)
app.include_router(accounts.public)
app.include_router(progress.router)
app.include_router(endless.router)
app.include_router(avatar.router)
app.include_router(quests.router)
app.include_router(cards.router)
app.include_router(ultimate.router)
app.include_router(packs.router)
app.include_router(squad.router)
app.include_router(season.router)
app.include_router(battles.router)
app.include_router(upgrades.router)
app.include_router(connections.router)


@app.exception_handler(RequestValidationError)
def invalid_input(_: Request, exc: RequestValidationError) -> JSONResponse:
    """422 with a plain detail string; never echo the input (it may not be encodable)."""
    detail = "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors())
    return JSONResponse({"detail": detail}, status_code=422)


@app.get("/health")
def health(session: Annotated[Session, Depends(get_session)]) -> dict[str, str]:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as e:
        raise HTTPException(status_code=503, detail="database unavailable") from e
    return {"status": "ok", "version": APP_VERSION, "migration": str(MIGRATION_HEAD)}
