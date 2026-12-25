"""python -m report [days]: the funnel and the reward loop, as totals. Read only; prints no one.

DATABASE_URL picks the database. Rounds, retention and the economy come from the game's own rows;
what those cannot tell is in daily_counts. README, "What is counted".
"""

import sys
from collections import Counter
from datetime import date, timedelta
from typing import Any

from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from app.db.models import (
    Card,
    DailyCount,
    GameSession,
    PackOpening,
    Question,
    SessionOwner,
    SessionPlayer,
    WalletEntry,
    XpAward,
)
from app.db.session import engine
from app.engine import clock
from app.engine import daily as calendar

DEPTH = ((1, "1 round"), (4, "2-4 rounds"), (9, "5-9 rounds"), (10**9, "10 or more"))


def _sessions(db: Session) -> list[tuple[Any, date, str, Any]]:
    """(who, day, mode, session): `who` is only ever compared, never printed."""
    out = []
    # shortcut: every session is read into memory, move to SQL past about 100,000 of them
    for owner in (SessionOwner.account_id, SessionPlayer.player):
        q = select(owner, GameSession.created_at, GameSession.mode, GameSession.id).join(
            GameSession, GameSession.id == owner.class_.session_id
        )
        out += [(who, calendar.puzzle_date(at), mode, sid) for who, at, mode, sid in db.execute(q)]
    return out


def build(db: Session, days: int = 30) -> dict[str, Any]:
    today = calendar.puzzle_date(clock.now())
    since = today - timedelta(days=days - 1)
    rows = _sessions(db)
    done = dict(
        db.execute(
            select(Question.session_id, func.count())
            .join(XpAward, XpAward.question_id == Question.id)
            .group_by(Question.session_id)
        ).all()
    )
    seen: dict[Any, set[date]] = {}
    for who, day, _, _ in rows:
        seen.setdefault(who, set()).add(day)
    new = {who: min(d) for who, d in seen.items() if min(d) >= since}
    finished = {who for who, _, _, sid in rows if sid in done}

    def back(n: int) -> tuple[int, int]:
        """(returned, cohort) for players whose n-th day after the first is over."""
        cohort = [w for w, first in new.items() if first + timedelta(days=n) < today]
        return sum(new[w] + timedelta(days=n) in seen[w] for w in cohort), len(cohort)

    per_day: Counter[tuple[Any, date]] = Counter()
    for who, day, _, sid in rows:
        if day >= since and done.get(sid):
            per_day[who, day] += done[sid]
    depth = Counter(next(label for top, label in DEPTH if n <= top) for n in per_day.values())
    daily = [sid for _, day, mode, sid in rows if mode == "daily" and day >= since]

    coins = select(WalletEntry.reason, func.sum(WalletEntry.amount)).where(WalletEntry.day >= since)
    money = db.execute(coins.group_by(WalletEntry.reason)).all()
    bought = select(func.count()).where(WalletEntry.reason == "pack", WalletEntry.day >= since)
    rarity = dict(db.execute(select(Card.card_id, Card.rarity)).all())
    packs: Counter[str] = Counter()
    cards: Counter[str] = Counter()
    for pack, ids, at in db.execute(
        select(PackOpening.pack, PackOpening.card_ids, PackOpening.created_at)
    ):
        if calendar.puzzle_date(at) >= since:
            packs[pack] += 1
            cards.update(rarity.get(i, "unknown") for i in ids)
    events: dict[str, int] = {}
    if inspect(db.connection()).has_table(DailyCount.__tablename__):
        q = select(DailyCount.name, func.sum(DailyCount.n)).where(DailyCount.day >= since)
        events = {name: int(n) for name, n in db.execute(q.group_by(DailyCount.name))}
    return {
        "days": days,
        "first_round": {"started": len(new), "completed": len(finished & new.keys())},
        "daily_run": {"started": len(daily), "completed": sum(s in done for s in daily)},
        "return": {"D1": back(1), "D7": back(7)},
        "depth": {label: depth[label] for _, label in DEPTH},
        "coins_earned": {r: int(n) for r, n in money if n > 0},
        "coins_spent": {r: -int(n) for r, n in money if n < 0},
        "packs_bought": db.scalar(bought),
        "packs_opened": dict(packs),
        "cards_drawn": dict(cards),
        "events": events,
    }


def text(data: dict[str, Any]) -> str:
    lines = [f"Last {data['days']} days (New York days). Totals only."]
    for key, label in (("first_round", "New players"), ("daily_run", "Ultimate Runs")):
        lines.append(f"{label}: {data[key]['started']} started, {data[key]['completed']} finished")
    for label, (got, cohort) in data["return"].items():
        rate = f" ({got / cohort:.0%})" if cohort else ""
        lines.append(f"{label} return: {got} of {cohort}{rate}")
    lines.append(f"Packs bought: {data['packs_bought']}")
    for key, label in (
        ("depth", "Finished rounds per player and day"),
        ("events", "Events"),
        ("coins_earned", "Coins earned"),
        ("coins_spent", "Coins spent"),
        ("packs_opened", "Packs opened"),
        ("cards_drawn", "Cards drawn by rarity"),
    ):
        got = ", ".join(f"{k} {v}" for k, v in sorted(data[key].items())) or "none"
        lines.append(f"{label}: {got}")
    return "\n".join(lines)


if __name__ == "__main__":
    with Session(engine) as db:
        print(text(build(db, int(sys.argv[1]) if len(sys.argv) > 1 else 30)))
