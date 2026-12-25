"""Season mode: schedule, simulated league and what finishing a game pays. Server only."""

import random
import secrets
import uuid
from datetime import date
from typing import Any

from sqlalchemy import inspect, select, update
from sqlalchemy.orm import Session

from app.db.models import Card, PlayerProgress, Season, SeasonGame, Team
from app.engine import counts, quests
from app.engine import tuning as t
from app.nfl import matchup, rewards
from app.nfl.packs import PackError


def active(db: Session, pid: uuid.UUID) -> Season | None:
    return db.scalar(select(Season).where(Season.progress_id == pid, Season.status == "active"))


def played(db: Session, season: Season) -> list[SeasonGame]:
    return list(
        db.scalars(
            select(SeasonGame).where(SeasonGame.season_id == season.id).order_by(SeasonGame.game)
        )
    )


def teams_of(db: Session) -> list[str]:
    return list(db.scalars(select(Team.name).order_by(Team.name)))


def schedule(season: Season, teams: list[str]) -> list[tuple[str, bool]]:
    """(opponent, at home) for games 1-21; home and away alternate from a random start."""
    rng = random.Random(f"{season.seed}:schedule")
    order: list[str] = []
    while len(order) < t.SEASON_GAMES + len(t.PLAYOFF_PAY):
        order += rng.sample(teams, len(teams))
    first = rng.random() < 0.5
    return [(name, first ^ bool(n % 2)) for n, name in enumerate(order[: t.SEASON_GAMES + 4])]


def standings(season: Season, teams: list[str], wins: int, games: int) -> list[dict[str, Any]]:
    """The player among 31 simulated teams after `games` regular-season games."""
    rng = random.Random(f"{season.seed}:league")
    others = rng.sample(teams, min(len(teams), 31))
    table: list[dict[str, Any]] = [
        {"name": "Your squad", "you": True, "wins": wins, "losses": games - wins}
    ]
    for name in others:
        r = random.Random(f"{season.seed}:league:{name}")
        strength = r.uniform(0.2, 0.8)
        won = sum(r.random() < strength for _ in range(games))
        table.append({"name": name, "you": False, "wins": won, "losses": games - won})
    table.sort(key=lambda x: (-x["wins"], not x["you"], x["name"]))
    return [x | {"rank": n} for n, x in enumerate(table, 1)]


def record(games: list[SeasonGame]) -> tuple[int, int]:
    """Regular-season wins and losses."""
    done = [g.result["won"] for g in games if g.result and g.game <= t.SEASON_GAMES]
    return sum(done), len(done) - sum(done)


def start(db: Session, row: PlayerProgress) -> Season:
    """The active season, or a new one."""
    if season := active(db, row.id):
        return season
    last = db.scalar(
        select(Season.number)
        .where(Season.progress_id == row.id)
        .order_by(Season.number.desc())
        .limit(1)
    )
    season = Season(
        id=uuid.uuid4(),
        progress_id=row.id,
        number=(last or 0) + 1,
        status="active",
        difficulty=row.state.get("difficulty", "easy"),
        seed=secrets.token_hex(16),
    )
    db.add(season)
    counts.count(db, "season_started")
    db.flush()
    return season


def opponent(
    db: Session, season: Season, game: int, exclude: list[str]
) -> tuple[dict[str, Any], bool]:
    name, home = schedule(season, teams_of(db))[game - 1]
    pool = list(db.scalars(select(Card)))
    target = matchup.season_target(game, season.difficulty)
    return matchup.opponent(pool, f"{season.seed}:{game}", target, name, exclude), home


def kickoff(db: Session, row: PlayerProgress, season: Season) -> SeasonGame:
    """Start the next game, snapshotting the squad. Starting it again returns the same game."""
    games = played(db, season)
    if games and games[-1].result is None:
        return games[-1]
    number = len(games) + 1
    lineup = matchup.lineup(db, row)
    if not lineup:
        raise PackError(409, "put at least one card in your squad first")
    foe, home = opponent(db, season, number, [c["card_id"] for c in lineup.values()])
    game = SeasonGame(
        season_id=season.id,
        game=number,
        seed=secrets.token_hex(16),
        opponent=foe | {"home": home},
        snapshot=lineup,
        trivia={},
    )
    db.add(game)
    db.flush()
    return game


def finish(
    db: Session, row: PlayerProgress, season: Season, game: SeasonGame, clutch: bool, day: date
) -> None:
    """Play the game and pay it, once. The caller checked that it has no result yet."""
    result = matchup.play(game.seed, game.snapshot, game.opponent["slots"], clutch)
    game.result = result
    db.flush()
    won, number = result["won"], game.game
    wins, _ = record(played(db, season))
    due = [0, 0, 0]
    if won and any(c["level"] for c in game.snapshot.values()):
        row.state = quests.unlock(row.state, ["upgraded_win"], day)
    pack = None
    notes: list[str] = []

    def add(amounts: tuple[int, int, int], note: str) -> None:
        for i, a in enumerate(amounts):
            due[i] += a
        notes.append(note)

    if number <= t.SEASON_GAMES:
        if won:
            add(t.SEASON_WIN, "Win")
        if number == t.SEASON_GAMES:
            add(t.SEASON_PLAYED, "Season played")
            if wins >= t.BONUS_WINS:
                add(t.SEASON_BONUS, f"{t.BONUS_WINS} wins or more")
            if wins < t.PLAYOFF_WINS:
                season.status = "finished"
    elif won:
        round_ = number - t.SEASON_GAMES - 1
        add(t.PLAYOFF_PAY[round_], t.PLAYOFF_NAMES[round_])
        if number == t.SEASON_GAMES + len(t.PLAYOFF_PAY):
            season.status = "finished"
            pack = t.CHAMPION_PACK
            notes.append("Champion")
            row.state = quests.unlock(row.state, ["champion"], day)
    else:
        season.status = "finished"
    row.state = row.state | {"seasoned": day.isoformat()}  # today's goals
    paid = rewards.pay(
        db, row, "season", f"{season.id.hex}:{number}", day, (due[0], due[1], due[2]), pack
    )
    game.result = result | {"rewards": paid | {"notes": notes}}
    if season.status == "finished":
        counts.count(db, "season_finished")
    db.flush()


def champion(games: list[SeasonGame]) -> bool:
    last = t.SEASON_GAMES + len(t.PLAYOFF_PAY)
    return any(g.game == last and g.result and g.result["won"] for g in games)


def move(db: Session, src: uuid.UUID, dst: uuid.UUID) -> None:
    """Sign-up import: the browser's seasons join the account's, renumbered after them."""
    if not inspect(db.connection()).has_table(Season.__tablename__):  # deployed, not yet migrated
        return
    if (mine := active(db, dst)) and (other := active(db, src)):
        # one stays active: the one further along
        behind = mine if len(played(db, other)) > len(played(db, mine)) else other
        behind.status = "abandoned"
        db.flush()
    last = db.scalar(
        select(Season.number)
        .where(Season.progress_id == dst)
        .order_by(Season.number.desc())
        .limit(1)
    )
    db.execute(
        update(Season)
        .where(Season.progress_id == src)
        .values(progress_id=dst, number=Season.number + (last or 0))
    )
