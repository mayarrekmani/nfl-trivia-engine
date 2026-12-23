"""Card battles: a ladder of generated squads, decided matchup by matchup. Server only."""

import secrets
import uuid
from datetime import date
from typing import Any

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.db.models import BattleProgress, Card, PlayerProgress
from app.engine import quests
from app.engine import tuning as t
from app.nfl import matchup, rewards, season
from app.nfl.packs import PackError


def ladder(db: Session, pid: uuid.UUID | None) -> BattleProgress:
    """The player's row, or an unsaved empty one."""
    row = db.get(BattleProgress, pid) if pid else None
    return row or BattleProgress(progress_id=pid, stars={}, current=None)


def next_stage(stars: dict[str, int]) -> int:
    return min(t.LADDER_STAGES, max((int(s) for s in stars), default=0) + 1)


def opponent(db: Session, stage: int, difficulty: str, exclude: list[str]) -> dict[str, Any]:
    """The same squad for a stage every time, apart from the player's own lineup cards."""
    teams = season.teams_of(db)
    name = t.BOSS_NAMES.get(stage) or teams[stage % len(teams)]
    pool = list(db.scalars(select(Card)))
    target = matchup.stage_target(stage, difficulty)
    return matchup.opponent(pool, f"stage:{stage}:{difficulty}", target, name, exclude)


def start(db: Session, row: PlayerProgress, stage: int) -> BattleProgress:
    """Begin a battle. Asking for the open one returns it; another stage replaces it."""
    mine = ladder(db, row.id)
    now = mine.current
    if now and not now["done"] and now["stage"] == stage:
        return mine
    if not 1 <= stage <= next_stage(mine.stars):
        raise PackError(409, "clear the stage before this one first")
    lineup = matchup.lineup(db, row)
    if not lineup:
        raise PackError(409, "put at least one card in your squad first")
    difficulty = row.state.get("difficulty", "easy")
    mine.current = {
        "id": uuid.uuid4().hex,
        "stage": stage,
        "difficulty": difficulty,
        "seed": secrets.token_hex(16),
        "lineup": lineup,
        "opponent": opponent(db, stage, difficulty, [c["card_id"] for c in lineup.values()]),
        "trivia": {},
        "matchups": [],
        "done": False,
    }
    db.add(mine)
    db.flush()
    return mine


def stars_for(won: int) -> int:
    return sum(won >= need for need in t.STAR_WINS)


def reveal(db: Session, row: PlayerProgress, mine: BattleProgress, boost: bool, day: date) -> None:
    """Decide the next matchup; the last one finishes and pays the battle, once."""
    now = dict(mine.current or {})
    slot = matchup.ORDER[len(now["matchups"])]
    a, b = now["lineup"].get(slot), now["opponent"]["slots"].get(slot)
    if boost and a is None:
        raise PackError(422, "no card to boost there")
    won = matchup.duel(now["seed"], slot, a, b, boost)
    now["matchups"] = [*now["matchups"], {"slot": slot, "won": won, "boosted": boost}]
    if len(now["matchups"]) == len(matchup.ORDER):
        now |= {"done": True} | _finish(db, row, mine, now, day)
    mine.current = now
    db.flush()


def _finish(
    db: Session, row: PlayerProgress, mine: BattleProgress, now: dict[str, Any], day: date
) -> dict[str, Any]:
    stage, key = now["stage"], str(now["stage"])
    up = sum(m["won"] for m in now["matchups"])
    stars = stars_for(up)
    out: dict[str, Any] = {"won": up >= t.BATTLE_WINS, "stars": stars, "score": [up, 8 - up]}
    coins = training = 0
    pack = None
    first = stars > 0 and key not in mine.stars
    if first:
        coins = t.FIRST_CLEAR_COINS[0] + t.FIRST_CLEAR_COINS[1] * stage
        training = t.FIRST_CLEAR_TRAINING[0] + t.FIRST_CLEAR_TRAINING[1] * stage
        pack = t.STAGE_PACKS.get(stage)
    elif stars:
        coins = t.REPLAY_COINS
    if out["won"]:
        earned = [f"stage_{stage}"] if stage in (10, 30) else []
        if any(c["level"] for c in now["lineup"].values()):
            earned.append("upgraded_win")
        row.state = quests.unlock(row.state, earned, day)
    if stars:
        mine.stars = mine.stars | {key: max(stars, mine.stars.get(key, 0))}
    paid = rewards.pay(db, row, "battle", now["id"], day, (coins, 0, training), pack)
    return out | {"first": first, "rewards": paid}


def move(db: Session, src: uuid.UUID, dst: uuid.UUID) -> None:
    """Sign-up import: the better stars of both, stage by stage."""
    if not inspect(db.connection()).has_table(BattleProgress.__tablename__):  # not yet migrated
        return
    other = db.get(BattleProgress, src)
    if other is None:
        return
    mine = ladder(db, dst)
    stages = {*mine.stars, *other.stars}
    mine.stars = {s: max(mine.stars.get(s, 0), other.stars.get(s, 0)) for s in stages}
    if other.current and (mine.current is None or mine.current["done"]):
        mine.current = other.current  # an open battle beats a finished one
    db.add(mine)
    db.delete(other)
    db.flush()
