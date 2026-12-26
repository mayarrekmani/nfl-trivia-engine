"""Card battles: five cards a side, five rounds, one of two offered stats a round. Server only.

The player calls the stat, then both lock a card. The opponent's card comes from the battle's seed,
the called stat and their own cards, never from the player's card. docs/game-design.md.
"""

import random
import secrets
import uuid
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import case, func, inspect, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import (
    Account,
    BattleHand,
    BattleProgress,
    BattleResult,
    Card,
    PlayerProgress,
)
from app.engine import clock, counts, quests
from app.engine import daily as calendar
from app.engine import tuning as t
from app.nfl import matchup, positions, rewards, season
from app.nfl.packs import PackError

Entry = dict[str, Any]


def value(card: Entry, stat: str) -> int:
    """A card's number for a round: the stat, plus its upgrade level, plus the position bonus.
    A card from before the stats (no reload yet) stands on its rating."""
    stats = card.get("stats")
    base = stats[stat] + card["level"] if stats else card["rating"]
    bonus = t.BATTLE_BONUS if positions.group(card["position"]) in t.BATTLE_BONUS_FOR[stat] else 0
    return int(base) + bonus


def stat_order(seed: str) -> list[str]:
    return random.Random(f"{seed}:stats").sample(t.BATTLE_STATS, t.HAND)


def offered(seed: str, rounds: list[dict[str, Any]]) -> list[str]:
    """The stats to choose from this round: the next two not yet played, in the seed's order."""
    used = {r["stat"] for r in rounds}
    return [s for s in stat_order(seed) if s not in used][: t.STATS_OFFERED]


def pick(seed: str, n: int, stat: str, left: list[Entry]) -> Entry:
    """The opponent's card for round `n`: usually their best for the called stat, sometimes any."""
    rng = random.Random(f"{seed}:{n}")
    ranked = sorted(left, key=lambda c: (-value(c, stat), c["card_id"]))
    return ranked[0] if rng.random() < t.FOE_SHARPNESS else rng.choice(ranked)


def judge(stat: str, mine: Entry, theirs: Entry) -> str:
    """Higher number; level on numbers goes to the higher rating; level on both is nobody's."""
    a, b = (value(mine, stat), mine["rating"]), (value(theirs, stat), theirs["rating"])
    return "you" if a > b else "them" if b > a else "draw"


def score(now: dict[str, Any]) -> tuple[int, int]:
    won = [r["winner"] for r in now["rounds"]]
    return won.count("you"), won.count("them")


def _online(db: Session) -> bool:
    return inspect(db.connection()).has_table(BattleHand.__tablename__)  # migrated yet?


# ---- the hand ----


def hand(db: Session, row: PlayerProgress) -> list[Entry]:
    """The saved five, or the best five owned (squad cards first), one card per player."""
    mine = {c.card_id: matchup._entry(c, lv) for c, lv in matchup._owned(db, row.id)}
    saved = [mine[i] for i in row.state.get("hand", []) if i in mine]
    if len(saved) == t.HAND:
        return saved
    squad = {c["card_id"] for c in matchup.lineup(db, row).values()}
    out: list[Entry] = []
    for c in sorted(
        mine.values(), key=lambda c: (c["card_id"] not in squad, -c["rating"], c["card_id"])
    ):
        if len(out) < t.HAND and c["player_id"] not in {x["player_id"] for x in out}:
            out.append(c)
    return out


def power(cards: list[Entry]) -> float:
    return round(sum(c["rating"] for c in cards) / t.HAND, 1)


def save_hand(db: Session, row: PlayerProgress, ids: list[str]) -> None:
    """Keep these five; none means the best five again, squad cards first."""
    if not ids:
        row.state = {k: v for k, v in row.state.items() if k != "hand"}
        db.flush()
        publish(db, row, hand(db, row))
        return
    owned = {c.card_id: c.player_id for c, _ in matchup._owned(db, row.id)}
    if len(ids) != t.HAND or any(i not in owned for i in ids):
        raise PackError(422, "choose five cards you own")
    if len({owned[i] for i in ids}) != t.HAND:
        raise PackError(422, "one card per player")
    row.state = row.state | {"hand": ids}
    db.flush()
    publish(db, row, hand(db, row))


def publish(db: Session, row: PlayerProgress, cards: list[Entry]) -> None:
    """An account's hand, as others may meet it. Guests have no name to show, so none for them."""
    if row.account_id is None or not _online(db) or len(cards) != t.HAND:
        return
    values = {"power": power(cards), "cards": cards}
    db.execute(
        insert(BattleHand)
        .values(progress_id=row.id, **values)
        .on_conflict_do_update(index_elements=["progress_id"], set_=values)
    )


# ---- battles ----


def ladder(db: Session, pid: uuid.UUID | None) -> BattleProgress:
    """The player's row, or an unsaved empty one."""
    row = db.get(BattleProgress, pid) if pid else None
    return row or BattleProgress(progress_id=pid, stars={}, current=None)


def current(mine: BattleProgress) -> dict[str, Any] | None:
    """The battle on the table. One from before v1.5.0 has no hand and is let go."""
    return mine.current if mine.current and "hand" in mine.current else None


def next_stage(stars: dict[str, int]) -> int:
    return min(t.LADDER_STAGES, max((int(s) for s in stars), default=0) + 1)


def practice_target(mine: float) -> float:
    """How strong the practice opponent is made, so a sensible player wins about half the time."""
    return mine + next(edge for low, edge in t.PRACTICE_EDGE if mine >= low)


def computer_hand(db: Session, seed: str, target: float, exclude: list[str]) -> list[Entry]:
    pool = list(db.scalars(select(Card)))
    eight = matchup.opponent(pool, seed, target, "", exclude)["slots"]
    return random.Random(f"{seed}:five").sample(list(eight.values()), min(t.HAND, len(eight)))


def _open(
    db: Session, row: PlayerProgress, make: dict[str, Any], cards: list[Entry]
) -> BattleProgress:
    mine = ladder(db, row.id)
    mine.current = make | {
        "id": uuid.uuid4().hex,
        "hand": cards,
        "rounds": [],
        "done": False,
        "touched": clock.now().isoformat(),
    }
    db.add(mine)
    counts.count(db, "battle_started")
    db.flush()
    return mine


def _ready(db: Session, row: PlayerProgress) -> list[Entry]:
    cards = hand(db, row)
    if len(cards) < t.HAND:
        raise PackError(409, "you need five cards to battle")
    return cards


def start(db: Session, row: PlayerProgress, stage: int) -> BattleProgress:
    """A campaign stage. An unfinished battle has to be finished or given up first."""
    mine = ladder(db, row.id)
    if (now := current(mine)) and not now["done"]:
        if now.get("stage") == stage:
            return mine
        raise PackError(409, "finish or give up your open battle first")
    if not 1 <= stage <= next_stage(mine.stars):
        raise PackError(409, "clear the stage before this one first")
    cards = _ready(db, row)
    difficulty = row.state.get("difficulty", "easy")
    teams = season.teams_of(db)
    seed = f"stage:{stage}:{difficulty}"
    ids = [c["card_id"] for c in cards]
    make = {
        "kind": "campaign",
        "stage": stage,
        "name": t.BOSS_NAMES.get(stage) or teams[stage % len(teams)],
        "seed": secrets.token_hex(16),
        "foe": computer_hand(db, seed, matchup.stage_target(stage, difficulty), ids),
        "foe_id": None,
    }
    return _open(db, row, make, cards)


def _rivals(db: Session, row: PlayerProgress, mine: float) -> list[tuple[BattleHand, str]]:
    """Other accounts' hands of similar power, leaving out anyone met in the cooldown."""
    since = clock.now() - timedelta(hours=t.COOLDOWN_HOURS)
    met = select(BattleResult.opponent_id).where(
        BattleResult.progress_id == row.id, BattleResult.created_at > since
    )
    q = (
        select(BattleHand, Account.username)
        .join(PlayerProgress, PlayerProgress.id == BattleHand.progress_id)
        .join(Account, Account.id == PlayerProgress.account_id)
        .where(
            BattleHand.progress_id != row.id,
            BattleHand.progress_id.not_in(met),
            BattleHand.power.between(mine - t.MATCH_BAND, mine + t.MATCH_BAND),
        )
        # a rival a little stronger than you comes first, as in practice (R958)
        .order_by(func.abs(BattleHand.power - practice_target(mine)))
        .limit(5)
    )
    return [(h, name) for h, name in db.execute(q)]


def match(db: Session, row: PlayerProgress, pvp: bool) -> BattleProgress:
    """Another account's saved hand when one is near enough, else a practice opponent."""
    mine = ladder(db, row.id)
    if (now := current(mine)) and not now["done"]:
        return mine
    cards = _ready(db, row)
    seed = secrets.token_hex(16)
    found: list[tuple[BattleHand, str]] = []
    if pvp and row.account_id is not None and _online(db):
        publish(db, row, cards)
        found = _rivals(db, row, power(cards))
    make: dict[str, Any]
    if found:
        other, name = secrets.choice(found)
        make = {"kind": "online", "name": name, "foe": other.cards,
                "foe_id": str(other.progress_id)}  # fmt: skip
    else:
        ids = [c["card_id"] for c in cards]
        make = {"kind": "practice", "name": "Practice opponent", "foe_id": None,
                "foe": computer_hand(db, seed, practice_target(power(cards)), ids)}  # fmt: skip
    return _open(db, row, make | {"stage": None, "seed": seed}, cards)


def lock(
    db: Session,
    row: PlayerProgress,
    mine: BattleProgress,
    card_id: str,
    day: date,
    stat: str | None = None,
) -> None:
    """Play one round; the last one finishes and pays the battle, once."""
    now = dict(mine.current or {})
    n = len(now["rounds"])
    stats = offered(now["seed"], now["rounds"])
    stat = stat or stats[0]  # a site from before the choice sends none
    if stat not in stats:
        raise PackError(422, "that stat is not offered this round")
    used = {r["mine"] for r in now["rounds"]}
    own = next((c for c in now["hand"] if c["card_id"] == card_id and card_id not in used), None)
    if own is None:
        raise PackError(422, "that card is not in your hand any more")
    gone = {r["theirs"]["card_id"] for r in now["rounds"]}
    foe = pick(now["seed"], n, stat, [c for c in now["foe"] if c["card_id"] not in gone])
    now["rounds"] = [*now["rounds"], {
        "stat": stat, "mine": card_id, "theirs": foe, "mine_value": value(own, stat),
        "theirs_value": value(foe, stat), "winner": judge(stat, own, foe),
    }]  # fmt: skip
    now["touched"] = clock.now().isoformat()
    if len(now["rounds"]) == t.HAND:
        up, down = score(now)
        now |= _finish(
            db, row, mine, now, "won" if up > down else "lost" if down > up else "draw", day
        )
    mine.current = now
    db.flush()


def give_up(db: Session, row: PlayerProgress, mine: BattleProgress, day: date) -> None:
    now = dict(mine.current or {})
    mine.current = now | _finish(db, row, mine, now, "lost", day) | {"forfeit": True}
    db.flush()


def expire(db: Session, row: PlayerProgress, mine: BattleProgress, day: date) -> bool:
    """A battle left alone for too long is a loss."""
    now = current(mine)
    if not now or now["done"]:
        return False
    idle = clock.now() - datetime.fromisoformat(now["touched"])
    if idle < timedelta(hours=t.BATTLE_TIMEOUT_HOURS):
        return False
    give_up(db, row, mine, day)
    return True


def _finish(
    db: Session,
    row: PlayerProgress,
    mine: BattleProgress,
    now: dict[str, Any],
    result: str,
    day: date,
) -> dict[str, Any]:
    out: dict[str, Any] = {"done": True, "result": result}
    coins = xp = training = 0
    pack = None
    stage = int(now["stage"] or 0)  # 0 outside the campaign
    if now["kind"] == "campaign":
        key = str(stage)
        up, down = score(now)
        stars = min(3, up - down) if result == "won" else 0
        first = stars > 0 and key not in mine.stars
        out |= {"stars": stars, "first": first}
        if first:
            coins = t.FIRST_CLEAR_COINS[0] + t.FIRST_CLEAR_COINS[1] * stage
            training = t.FIRST_CLEAR_TRAINING[0] + t.FIRST_CLEAR_TRAINING[1] * stage
            pack = t.STAGE_PACKS.get(stage)
        elif stars:
            coins = t.REPLAY_COINS
        if stars:
            mine.stars = mine.stars | {key: max(stars, mine.stars.get(key, 0))}
    elif now["kind"] == "practice":
        if result == "won":
            coins, xp, training = t.PRACTICE_WIN
    else:
        coins, xp, training = t.ONLINE_PAY[result]
        out["trophies"] = t.TROPHIES[result]
        db.add(BattleResult(
            id=uuid.UUID(now["id"]), progress_id=row.id, opponent_id=uuid.UUID(now["foe_id"]),
            result=result, trophies=t.TROPHIES[result], created_at=clock.now(),
        ))  # fmt: skip
        db.flush()
        if result == "won" and wins(db, row.id) % t.WINS_PER_PACK == 0:
            pack = t.ONLINE_PACK
    if result == "won":
        earned = [f"stage_{stage}"] if stage in (10, 30) else []
        if any(c["level"] for c in now["hand"]):
            earned.append("upgraded_win")
        row.state = quests.unlock(row.state, earned, day)
    row.state = row.state | {"fought": day.isoformat()}  # today's goals
    counts.count(db, "battle_finished")
    paid = rewards.pay(db, row, "battle", now["id"], day, (coins, xp, training), pack)
    _remember(row, now, result, paid, out.get("trophies"), day)
    return out | {"rewards": paid}


def _remember(
    row: PlayerProgress,
    now: dict[str, Any],
    result: str,
    paid: dict[str, Any],
    trophies: int | None,
    day: date,
) -> None:
    """The recap kept for the list of recent battles, newest first."""
    up, down = score(now)
    won = [r for r in now["rounds"] if r["winner"] == "you"]
    best = max(won, key=lambda r: r["mine_value"] - r["theirs_value"], default=None)
    names = {c["card_id"]: c["name"] for c in now["hand"]}
    entry = {
        "at": clock.now().isoformat(), "day": day.isoformat(), "kind": now["kind"],
        # another account's name is never kept: it is looked up when read, so deletion holds
        "name": None if now["foe_id"] else now["name"], "foe_id": now["foe_id"],
        "stage": now["stage"], "result": result, "score": [up, down],
        "card": names[best["mine"]] if best else None, "stat": best["stat"] if best else None,
        "coins": paid["coins"], "xp": paid["xp"], "trophies": trophies,
    }  # fmt: skip
    row.state = row.state | {"battles": [entry, *row.state.get("battles", [])][: t.HISTORY]}


def wins(db: Session, pid: uuid.UUID) -> int:
    q = select(func.count()).select_from(BattleResult)
    return db.scalar(q.where(BattleResult.progress_id == pid, BattleResult.result == "won")) or 0


def boards(db: Session, pid: uuid.UUID | None, since: datetime) -> dict[str, Any]:
    """Weekly and all-time trophies: display names and numbers, nothing else."""
    if not _online(db):
        return {"trophies": 0, "week": [], "all": []}
    total = func.sum(BattleResult.trophies)
    out: dict[str, Any] = {}
    for key, start_ in (("week", since), ("all", None)):
        q = (
            select(Account.username, total, func.max(case((PlayerProgress.id == pid, 1), else_=0)))
            .join(PlayerProgress, PlayerProgress.id == BattleResult.progress_id)
            .join(Account, Account.id == PlayerProgress.account_id)
            .group_by(Account.id)
            .having(total > 0)
            .order_by(total.desc(), Account.username)
            .limit(10)
        )
        if start_:
            q = q.where(BattleResult.created_at >= start_)
        out[key] = [
            {"rank": i, "name": name, "trophies": int(n), "you": bool(you)}
            for i, (name, n, you) in enumerate(db.execute(q), 1)
        ]
    mine = select(func.coalesce(total, 0)).where(BattleResult.progress_id == pid)
    return out | {"trophies": int(db.scalar(mine) or 0) if pid else 0}


def recent(db: Session, pid: uuid.UUID, limit: int = 20) -> list[dict[str, Any]]:
    """The player's last online battles: who, how it ended and the trophies. Display names only."""
    q = (
        select(BattleResult, Account.username)
        .outerjoin(PlayerProgress, PlayerProgress.id == BattleResult.opponent_id)
        .outerjoin(Account, Account.id == PlayerProgress.account_id)
        .where(BattleResult.progress_id == pid)
        .order_by(BattleResult.created_at.desc())
        .limit(limit)
    )
    return [
        {"name": name or "A former player", "result": r.result, "trophies": r.trophies,
         "day": calendar.puzzle_date(r.created_at).isoformat()}
        for r, name in db.execute(q)
    ]  # fmt: skip


def history(db: Session, row: PlayerProgress) -> list[dict[str, Any]]:
    """The kept recaps as the browser may see them: names as they are now, never an account's id."""
    kept = row.state.get("battles", [])
    ids = [uuid.UUID(e["foe_id"]) for e in kept if e["foe_id"]]
    q = (
        select(PlayerProgress.id, Account.username)
        .join(Account, Account.id == PlayerProgress.account_id)
        .where(PlayerProgress.id.in_(ids))
    )
    names = {str(i): n for i, n in db.execute(q)} if ids else {}
    return [
        {k: v for k, v in e.items() if k != "foe_id"}
        | ({"name": names.get(e["foe_id"], "A former player")} if e["foe_id"] else {})
        for e in kept
    ]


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
    guest, account = db.get(PlayerProgress, src), db.get(PlayerProgress, dst)
    if guest and account:
        both = [*guest.state.get("battles", []), *account.state.get("battles", [])]
        newest = sorted(both, key=lambda e: e["at"], reverse=True)[: t.HISTORY]
        account.state = account.state | {"battles": newest}
    db.add(mine)
    db.delete(other)
    db.flush()
