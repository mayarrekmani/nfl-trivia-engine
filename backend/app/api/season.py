"""Season mode (flag `season`). The client names a game, no more."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api import trivia
from app.api.deps import Db, User, require
from app.api.progress import Anon, _row
from app.db.models import PlayerProgress, Season, SeasonGame
from app.engine import clock, progress
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import matchup, rewards, season
from app.nfl.packs import PackError

router = APIRouter(
    prefix="/season",
    dependencies=[Depends(require(f)) for f in ("season", "ultimate", "packs", "squad")],
)


HISTORY = 10  # seasons listed; older ones stay stored


def _day() -> Any:
    return calendar.puzzle_date(clock.now())


def _round(number: int) -> str:
    over = number - t.SEASON_GAMES
    return t.PLAYOFF_NAMES[over - 1] if over > 0 else f"Game {number}"


def _clutch(db: Session, game: SeasonGame) -> dict[str, Any]:
    open_ = trivia.status(db, game.trivia)
    return {
        "moments": matchup.moments(game.seed, game.snapshot, game.opponent["slots"]),
        "asked": bool(game.trivia.get("questions")),
        "earned": open_["earned"] > 0,
        "open": open_["open"],
    }


def _recap(db: Session, x: Season) -> dict[str, Any]:
    """A finished season in numbers: record, what it paid and who carried it."""
    games = season.played(db, x)
    wins, losses = season.record(games)
    paid = {"coins": 0, "xp": 0, "training": 0}
    edge: dict[str, float] = {}
    for g in games:
        if not g.result:
            continue
        for k in paid:
            paid[k] += g.result.get("rewards", {}).get(k, 0)
        for pair in g.result.get("breakdown", []):
            if pair["name"]:
                edge[pair["name"]] = edge.get(pair["name"], 0) + pair["ours"] - pair["theirs"]
    best = sorted((e for e in edge.items() if e[1] > 0), key=lambda e: -e[1])[:3]
    return {
        "number": x.number, "wins": wins, "losses": losses, "champion": season.champion(games),
        "rewards": paid, "standouts": [{"name": n, "margin": round(m, 1)} for n, m in best],
    }  # fmt: skip


def _overview(db: Session, row: PlayerProgress) -> dict[str, Any]:
    all_ = list(
        db.scalars(select(Season).where(Season.progress_id == row.id).order_by(Season.number))
    )
    history = []
    for x in all_[-HISTORY:]:
        games = season.played(db, x)
        wins, losses = season.record(games)
        history.append({"number": x.number, "status": x.status, "wins": wins, "losses": losses,
                        "champion": season.champion(games)})  # fmt: skip
    squad = matchup.lineup(db, row)
    out: dict[str, Any] = {
        "season": None,
        "history": history,
        "caps": rewards.caps(row, "season", _day()),
        "squad": {"power": matchup.power(squad), "empty": len(t.SQUAD_WEIGHTS) - len(squad)},
    }
    current = season.active(db, row.id)
    if current is None:
        if all_ and all_[-1].status == "finished":
            out["recap"] = _recap(db, all_[-1])
        return out
    games = season.played(db, current)
    wins, losses = season.record(games)
    done = [g for g in games if g.result]
    number = len(done) + 1
    pending = games[-1] if games and games[-1].result is None else None
    if pending:
        foe, home, lineup = pending.opponent, pending.opponent["home"], pending.snapshot
    else:
        foe, home = season.opponent(db, current, number, [c["card_id"] for c in squad.values()])
        lineup = squad
    teams = season.teams_of(db)
    out["season"] = {
        "number": current.number,
        "difficulty": current.difficulty,
        "wins": wins,
        "losses": losses,
        "games": [
            {"game": g.game, "round": _round(g.game), "opponent": g.opponent["name"],
             "home": g.opponent["home"], "won": g.result["won"], "score": g.result["score"]}
            for g in done if g.result
        ],
        "standings": season.standings(current, teams, wins, min(len(done), t.SEASON_GAMES)),
        "playoff_wins_needed": t.PLAYOFF_WINS,
        "next": {
            "game": number,
            "round": _round(number),
            "playoff": number > t.SEASON_GAMES,
            "opponent": foe,
            "home": home,
            "lineup": lineup,
            "power": matchup.power(lineup),
            "started": pending is not None,
            "clutch": _clutch(db, pending) if pending else None,
            # shortcut: a tab from before v1.5.0 needs this to offer "Kick off"; remove after v1.5.0
            "trivia": {"asked": 0, "most": 0, "earned": 0, "open": None} if pending else None,
        },
    }  # fmt: skip
    return out


@router.get("")
def read(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Reading creates nothing, so the home page can ask for every visitor."""
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    row = db.scalars(select(PlayerProgress).where(where)).first() if user or x_player else None
    return _overview(db, row or PlayerProgress(state=progress.new_state()))


@router.post("/start")
def start(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)
    season.start(db, row)
    out = _overview(db, row)
    db.commit()
    return out


def _current(db: Session, row: PlayerProgress) -> Season:
    current = season.active(db, row.id)
    if current is None:
        raise HTTPException(409, "there is no active season")
    return current


@router.post("/game")
def kickoff(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)
    try:
        season.kickoff(db, row, _current(db, row))
    except PackError as e:
        raise HTTPException(e.status, e.message) from None
    out = _overview(db, row)
    db.commit()
    return out


@router.post("/question", response_model=s.Challenge)
def question(db: Db, user: User, x_player: Anon = None) -> s.Challenge:
    row = _row(db, user, x_player)
    current = _current(db, row)
    games = season.played(db, current)
    if not games or games[-1].result is not None:
        raise HTTPException(409, "start the game first")
    game = games[-1]
    if not matchup.moments(game.seed, game.snapshot, game.opponent["slots"]):
        raise HTTPException(409, "this game has no clutch moment")
    game.trivia, challenge = trivia.clutch(db, user, game.trivia, current.difficulty, game.seed)
    db.commit()
    return challenge


class PlayIn(BaseModel):
    season: Annotated[int, Field(ge=1, le=1_000_000)]
    game: Annotated[int, Field(ge=1, le=99)]


@router.post("/play")
def play(body: PlayIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Play a started game. Asking again returns the stored result and pays nothing."""
    row = _row(db, user, x_player)
    chosen = db.scalar(
        select(Season).where(Season.progress_id == row.id, Season.number == body.season)
    )
    games = season.played(db, chosen) if chosen else []
    game = next((g for g in games if g.game == body.game), None)
    if chosen is None or game is None:
        raise HTTPException(409, "that game has not been started")
    if game.result is None:
        if chosen.status != "active":
            raise HTTPException(409, "that season is over")
        season.finish(db, row, chosen, game, trivia.correct(db, game.trivia) > 0, _day())
    out = {
        "game": body.game,
        "round": _round(body.game),
        "opponent": game.opponent,
        "lineup": game.snapshot,
        "result": game.result,
        "champion": season.champion(season.played(db, chosen)),
        "season_over": chosen.status != "active",
        "overview": _overview(db, row),
    }
    db.commit()
    return out


@router.post("/sim")
def sim(body: PlayIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """Play on from game `body.game` to the end, stopping once at the door of the playoffs. A
    repeat names a game already played and is refused, so it cannot run past that stop."""
    row = _row(db, user, x_player)
    current = _current(db, row)
    games = season.played(db, current)
    number = len(games) + (0 if games and games[-1].result is None else 1)
    if (body.season, body.game) != (current.number, number):
        raise HTTPException(409, "the season has moved on")
    count = 0
    while current.status == "active":
        if body.game <= t.SEASON_GAMES < body.game + count:
            break
        try:
            game = season.kickoff(db, row, current)
        except PackError as e:
            db.rollback()
            raise HTTPException(e.status, e.message) from None
        season.finish(db, row, current, game, trivia.correct(db, game.trivia) > 0, _day())
        count += 1
    out = {"played": count, "overview": _overview(db, row)}
    db.commit()
    return out


@router.post("/abandon")
def abandon(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """No penalty; what was won stays paid."""
    row = _row(db, user, x_player)
    current = _current(db, row)
    if season.played(db, current):
        current.status = "abandoned"
    else:  # nothing happened: keep no row, so start and abandon cannot pile them up
        db.delete(current)
    db.flush()
    out = _overview(db, row)
    db.commit()
    return out
