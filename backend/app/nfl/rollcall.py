"""Roll Call: name everything on a list against the clock (flag `rollcall`). Server only.

The lists are written by `python -m rollcall_data` and never sent before the attempt ends. Every
name is checked here, against the clock here.
"""

import json
import random
import uuid
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import delete, func, inspect, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import (
    Account,
    Player,
    PlayerAlias,
    PlayerBio,
    PlayerProgress,
    PlayerTeamHistory,
    RollcallAttempt,
    Team,
)
from app.engine import clock, counts
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import rewards
from app.nfl.names import normalize
from app.nfl.pictures import pictures
from app.nfl.players import resolve

FILE = Path(__file__).resolve().parents[2] / "rollcall_data" / "puzzles.json"
MIN_ANSWERS, MAX_ANSWERS = 5, 40
HONORS = ("all_pro", "super_bowl")
ARCHIVE_DAYS = 30
MAX_CHOICES = 12
MAX_WRONG = 100

Puzzle = dict[str, Any]


@lru_cache
def _read(path: str) -> list[Puzzle]:
    found: list[Puzzle] = json.loads(Path(path).read_text(encoding="utf-8"))
    return found


def puzzles() -> list[Puzzle]:
    return _read(settings.rollcall_file or str(FILE))


def scheduled(day: date, items: list[Puzzle]) -> Puzzle:
    """The list of a day: statistics one day, honors the next, each kind in a seeded order."""
    usable = sorted(
        (p for p in items if p["id"] not in t.ROLLCALL_BLOCKLIST), key=lambda p: p["id"]
    )
    kinds = [[p for p in usable if (p["family"] in HONORS) is honors] for honors in (False, True)]
    for k, kind in enumerate(kinds):
        random.Random(f"rollcall:{k}").shuffle(kind)
    n = (day - t.ROLLCALL_EPOCH).days
    pool = kinds[n % 2] or kinds[(n + 1) % 2]
    return pool[(n // 2) % len(pool)]


def by_id(puzzle_id: str) -> Puzzle | None:
    return next((p for p in puzzles() if p["id"] == puzzle_id), None)


def today() -> date:
    return calendar.puzzle_date(clock.now())


def mine(db: Session, pid: uuid.UUID, day: date) -> RollcallAttempt | None:
    """The one ranked attempt of a day."""
    return db.scalars(
        select(RollcallAttempt).where(
            RollcallAttempt.progress_id == pid,
            RollcallAttempt.day == day,
            RollcallAttempt.ranked,
        )
    ).first()


def running(db: Session, row: PlayerProgress) -> RollcallAttempt | None:
    """Closes every attempt whose time is over, whatever its day, and returns the ranked one
    still open: a clock started just before midnight keeps running after it."""
    open_ = db.scalars(
        select(RollcallAttempt).where(
            RollcallAttempt.progress_id == row.id, RollcallAttempt.finished_at.is_(None)
        )
    ).all()
    for a in open_:
        expire(db, row, a)
    return next((a for a in open_ if a.ranked and a.finished_at is None), None)


def start(db: Session, row: PlayerProgress, day: date | None) -> RollcallAttempt:
    """Today's ranked attempt, or an unranked one at a past day's list. An open attempt is
    handed back as it stands, so a reload never gets a new timer."""
    now_day = today()
    day = day or now_day
    if not now_day - timedelta(days=ARCHIVE_DAYS) <= day <= now_day:
        raise LookupError("that day's list cannot be played")
    live = running(db, row)
    if live and live.day == day:
        return live  # its list is never opened for practice while it is still being played
    ranked = day == now_day
    if ranked:
        found = mine(db, row.id, day)
    else:
        found = db.scalars(
            select(RollcallAttempt).where(
                RollcallAttempt.progress_id == row.id,
                RollcallAttempt.day == day,
                RollcallAttempt.ranked.is_(False),
                RollcallAttempt.finished_at.is_(None),
            )
        ).first()
    if found:
        expire(db, row, found)
        if ranked or found.finished_at is None:
            return found
    at = clock.now()
    a = RollcallAttempt(
        id=uuid.uuid4(), progress_id=row.id, day=day, puzzle_id=scheduled(day, puzzles())["id"],
        ranked=ranked, started_at=at, ends_at=at + timedelta(seconds=t.ROLLCALL_SECONDS),
        found=[], wrong=[], correct=0, score=0,
    )  # fmt: skip
    db.add(a)
    db.flush()
    counts.count(db, "rollcall_started" if ranked else "rollcall_practice")
    return a


def expire(db: Session, row: PlayerProgress, a: RollcallAttempt) -> None:
    deadline = a.ends_at + timedelta(seconds=t.ROLLCALL_GRACE_SECONDS)
    if a.finished_at is None and clock.now() > deadline:
        finish(db, row, a, a.ends_at)


def names(a: RollcallAttempt) -> list[dict[str, Any]]:
    """The entries of `found` that are names; the other one, if any, records the hint."""
    return [f for f in a.found if "id" in f]


def hinted(a: RollcallAttempt) -> str | None:
    return next((f["hint"] for f in a.found if "hint" in f), None)


def extra_seconds(a: RollcallAttempt) -> int:
    return sum(f.get("plus", 0) for f in a.found)


def limit_seconds(a: RollcallAttempt) -> int:
    """The clock this attempt began with, kept on the row as its deadline (R1131)."""
    return round((a.ends_at - a.started_at).total_seconds()) - extra_seconds(a)


def streak(found: list[dict[str, Any]]) -> int:
    return next((int(f.get("run", 0)) for f in reversed(found) if "id" in f), 0)


def score_of(a: RollcallAttempt) -> int:
    total = sum(t.ROLLCALL_POINTS + f["bonus"] for f in names(a))
    return max(0, total - (t.ROLLCALL_HINT_COST if hinted(a) else 0))


def hint(db: Session, a: RollcallAttempt) -> None:
    """Point at the first missing name. The caller refused a second hint and a closed attempt."""
    puzzle = by_id(a.puzzle_id)
    assert puzzle is not None
    have = {f["id"] for f in names(a)}
    missing = next(x["player_id"] for x in puzzle["answers"] if x["player_id"] not in have)
    a.found = [*a.found, {"hint": missing}]
    a.score = score_of(a)
    db.flush()


def band(share: float) -> tuple[int, int]:
    """(XP, coins) for the share of the list found."""
    return next(((xp, c) for floor, xp, c in t.ROLLCALL_BANDS if share >= floor), (0, 0))


def finish(db: Session, row: PlayerProgress, a: RollcallAttempt, at: datetime) -> None:
    """Close the attempt once; only the ranked one pays, so practice cannot be farmed."""
    if a.finished_at is not None:
        return
    a.finished_at = min(at, a.ends_at)
    if a.ranked:
        total = len((by_id(a.puzzle_id) or {}).get("answers", [])) or 1
        xp, coins = band(a.correct / total)
        if xp or coins:
            a.paid = rewards.pay(db, row, "rollcall", a.day.isoformat(), a.day, (coins, xp, 0))
        counts.count(db, "rollcall_finished")
    db.flush()


def _named(db: Session, puzzle: Puzzle, text: str) -> tuple[set[str], list[Player]]:
    """(the players a typed name means, players to choose from). A full name or alias stands for
    its players. A last name alone stands for one only when the whole player pool has no other
    for those seasons, so it never says who is on the list."""
    n = normalize(text)
    ids = set(resolve(db, text, None))  # the exact name first, so "Jr." is not the father
    if ids or len(n) < 3:
        return ids, []
    first, last = puzzle["seasons"]
    began = func.coalesce(Player.first_season, PlayerBio.rookie_season)  # neither: never played
    held = db.scalars(
        select(Player)
        .outerjoin(PlayerBio, PlayerBio.player_id == Player.player_id)
        .where(
            Player.player_id.in_(
                select(PlayerAlias.player_id).where(PlayerAlias.normalized.endswith(f" {n}"))
            ),
            began <= last,
            func.coalesce(Player.last_season, began) >= first,
        )
        .order_by(Player.display_name, Player.player_id)
        .limit(MAX_CHOICES + 1)
    ).all()
    if len(held) == 1:
        return {held[0].player_id}, []
    return set(), list(held)


def guess(
    db: Session, row: PlayerProgress, a: RollcallAttempt, text: str | None, player_id: str | None
) -> dict[str, Any]:
    """Check one name. The caller has expired the attempt and refused a finished one."""
    puzzle = by_id(a.puzzle_id)
    assert puzzle is not None
    choices: list[Player] = []
    if player_id:
        ids = {player_id}
    else:
        ids, choices = _named(db, puzzle, text or "")
    if choices:
        if len(choices) > MAX_CHOICES:
            return {"result": "vague"}
        return {
            "result": "choose",
            "choices": [
                {"player_id": p.player_id, "name": p.display_name, "position": p.position_group,
                 "first_season": p.first_season, "last_season": p.last_season}
                for p in choices
            ],
        }  # fmt: skip
    answers = [x["player_id"] for x in puzzle["answers"]]
    have = {f["id"] for f in names(a)}
    hit = [i for i in answers if i in ids]
    fresh = [i for i in hit if i not in have]
    if fresh:
        limit = limit_seconds(a)
        used = (clock.now() - a.started_at).total_seconds()
        bonus = round(t.ROLLCALL_SPEED_BONUS * max(0.0, min(1.0, 1 - used / limit)))
        found, extra = list(a.found), extra_seconds(a)
        added = 0
        for i in fresh:
            run, plus = streak(found) + 1, 0
            if run % t.ROLLCALL_STREAK == 0:
                plus = min(t.ROLLCALL_STREAK_SECONDS, t.ROLLCALL_STREAK_CAP - extra - added)
            found.append({"id": i, "bonus": bonus, "run": run, "plus": plus})
            added += plus
        a.found = found
        a.ends_at += timedelta(seconds=added)
        a.correct = len(names(a))
        a.score = score_of(a)
        if a.correct == len(answers):
            finish(db, row, a, clock.now())
        db.flush()
        return {"result": "correct"}
    key = player_id or normalize(text or "")
    if hit or key in a.wrong:
        return {"result": "repeat"}
    a.wrong = [*a.wrong, key][-MAX_WRONG:]
    if names(a):  # a wrong name ends the row
        last = max(k for k, f in enumerate(a.found) if "id" in f)
        a.found = [f | {"run": 0} if k == last else f for k, f in enumerate(a.found)]
    db.flush()
    return {"result": "wrong"}


def _colors(db: Session, ids: list[str], season: int) -> dict[str, str]:
    """player_id -> the colour of the last team they played for up to that season."""
    q = (
        select(PlayerTeamHistory.player_id, Team.color)
        .join(Team, Team.team_id == PlayerTeamHistory.team_id)
        .where(PlayerTeamHistory.player_id.in_(ids), PlayerTeamHistory.season <= season)
        .order_by(PlayerTeamHistory.season, PlayerTeamHistory.team_id)
    )
    return {pid: color for pid, color in db.execute(q) if color}


def view(db: Session, a: RollcallAttempt) -> dict[str, Any]:
    """What the browser may see: hints and the names already given; the rest only once over."""
    puzzle = by_id(a.puzzle_id)
    assert puzzle is not None
    done = a.finished_at is not None
    have = {f["id"] for f in names(a)}
    shown = [x["player_id"] for x in puzzle["answers"] if done or x["player_id"] in have]
    faces, colors = pictures(db, shown), _colors(db, shown, puzzle["seasons"][1])
    slots = []
    for x in puzzle["answers"]:
        pid = x["player_id"]
        slot: dict[str, Any] = {"hint": x["hint"], "name": None}
        if done or pid in have:
            slot |= {
                "name": x["name"],
                "headshot_url": None if faces[pid]["credit"] else faces[pid]["picture"],
            }
            slot["color"] = colors.get(pid)
        elif pid == hinted(a):
            slot["letter"] = x["name"][0]
        if done:
            slot["missed"] = pid not in have
        slots.append(slot)
    return {
        "id": a.id, "day": a.day, "ranked": a.ranked, "title": puzzle["title"],
        "hint": puzzle["hint"], "difficulty": puzzle["difficulty"], "slots": slots,
        "found": a.correct, "total": len(slots), "score": a.score, "ends_at": a.ends_at,
        "server_now": clock.now(), "seconds": limit_seconds(a), "done": done,
        "streak": streak(a.found), "extra": extra_seconds(a),
        "hint_used": hinted(a) is not None, "hint_cost": t.ROLLCALL_HINT_COST,
        "rule": puzzle["rule"] if done else None,
        "source": puzzle["source"] if done else None,
        "paid": a.paid,
    }  # fmt: skip


def board(db: Session, pid: uuid.UUID | None) -> dict[str, Any]:
    """Today's and all-time ranked scores: display names and numbers. More points first, then
    less time used, then the earlier finish."""
    used = RollcallAttempt.finished_at - RollcallAttempt.started_at
    out: dict[str, Any] = {}
    for key, day in (("today", today()), ("all", None)):
        q = (
            select(
                Account.username,
                func.sum(RollcallAttempt.score),
                func.bool_or(PlayerProgress.id == pid) if pid else func.bool_or(False),
            )
            .join(PlayerProgress, PlayerProgress.id == RollcallAttempt.progress_id)
            .join(Account, Account.id == PlayerProgress.account_id)
            .where(RollcallAttempt.ranked, RollcallAttempt.finished_at.is_not(None))
            .group_by(Account.id)
            .having(func.sum(RollcallAttempt.score) > 0)
            .order_by(
                func.sum(RollcallAttempt.score).desc(),
                func.sum(used),
                func.max(RollcallAttempt.finished_at),
            )
            .limit(10)
        )
        if day:
            q = q.where(RollcallAttempt.day == day)
        out[key] = [
            {"rank": i, "name": name, "score": int(score), "you": bool(you)}
            for i, (name, score, you) in enumerate(db.execute(q), 1)
        ]
    return out


def move(db: Session, src: uuid.UUID, dst: uuid.UUID) -> int:
    """Sign-up import: attempts follow, except a ranked day the account already has. Returns the
    XP those dropped days paid, so it is not merged in a second time."""
    if not inspect(db.connection()).has_table(RollcallAttempt.__tablename__):  # before 0020
        return 0
    taken = select(RollcallAttempt.day).where(
        RollcallAttempt.progress_id == dst, RollcallAttempt.ranked
    )
    twice = db.scalars(
        delete(RollcallAttempt)
        .where(
            RollcallAttempt.progress_id == src,
            RollcallAttempt.ranked,
            RollcallAttempt.day.in_(taken),
        )
        .returning(RollcallAttempt.paid)
    ).all()
    db.execute(
        update(RollcallAttempt).where(RollcallAttempt.progress_id == src).values(progress_id=dst)
    )
    return sum((paid or {}).get("xp", 0) for paid in twice)
