"""Player lookup: details, search and alias resolution."""

from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import Player, PlayerAlias, PlayerTeamHistory
from app.nfl.categories import available
from app.nfl.eligibility import num
from app.nfl.names import normalize, strip_suffix


def resolve(db: Session, answer: str | None, player_id: str | None) -> list[str]:
    """Player IDs an answer can mean: the ID itself, or every player with that alias."""
    if player_id:
        return [player_id] if db.get(Player, player_id) else []
    n = normalize(answer or "")
    if not n:
        return []
    # the exact name first: "Frank Gore Jr." must not fall back to "Frank Gore"
    for form in (n, strip_suffix(n)):
        ids = sorted(
            db.scalars(
                select(PlayerAlias.player_id).where(PlayerAlias.normalized == form).distinct()
            )
        )
        if ids:
            return ids
    return []


def search(db: Session, q: str) -> list[Player]:
    n = normalize(q)
    if len(n) < 2:
        return []
    ids = (
        select(PlayerAlias.player_id)
        .where(PlayerAlias.normalized.like(f"{n}%") | PlayerAlias.normalized.like(f"% {n}%"))
        .distinct()
    )
    return list(
        db.scalars(
            select(Player)
            .where(Player.player_id.in_(ids))
            .order_by(Player.last_season.desc().nulls_last(), Player.display_name)
            .limit(8)
        )
    )


def detail(db: Session, p: Player, cutoff: int) -> dict[str, Any]:
    teams = db.execute(
        select(PlayerTeamHistory)
        .where(PlayerTeamHistory.player_id == p.player_id, PlayerTeamHistory.season <= cutoff)
        .order_by(
            PlayerTeamHistory.season, PlayerTeamHistory.season_type, PlayerTeamHistory.team_id
        )
    ).scalars()
    columns = ["games", "passing_interceptions", *available()]
    sums = ", ".join(f"SUM({c}) AS {c}" for c in columns)
    career: dict[str, dict[str, Any]] = {"REG": {}, "POST": {}}
    for r in db.execute(
        text(
            f"SELECT season_type, {sums} FROM player_season_stats WHERE player_id = :p "
            "AND season <= :c GROUP BY season_type"
        ),
        {"p": p.player_id, "c": cutoff},
    ).mappings():
        career[r["season_type"]] = {c: num(r[c]) for c in columns}
    return {
        "player_id": p.player_id,
        "name": p.display_name,
        "position": p.position_group or p.position,
        "birth_date": p.birth_date,
        "headshot_url": p.headshot_url,
        "active": p.active,
        "first_season": p.first_season,
        "last_season": p.last_season,
        "teams": [
            {
                "season": t.season,
                "season_type": t.season_type,
                "team_id": t.team_id,
                "games": t.games,
            }
            for t in teams
        ],
        "career": career,
    }


def random_player(db: Session, position: str | None, status: str) -> Player | None:
    q = select(Player).where(Player.headshot_url.is_not(None))
    if position:
        q = q.where(Player.position_group == position.upper())
    if status != "any":
        q = q.where(Player.active == (status == "active"))
    return db.scalars(q.order_by(func.random()).limit(1)).first()


def favorite_team(db: Session, progress_id: object) -> str | None:
    """The team of most of the players this person has named in paid rounds."""
    name: str | None = db.scalar(
        text(
            "SELECT t.name FROM xp_awards x "
            "JOIN user_answers a ON a.question_id = x.question_id AND a.result = 'correct' "
            "JOIN (SELECT DISTINCT player_id, team_id FROM player_team_history) h "
            "ON h.player_id = a.player_id JOIN teams t ON t.team_id = h.team_id "
            "WHERE x.progress_id = :p GROUP BY t.name ORDER BY COUNT(*) DESC, t.name LIMIT 1"
        ),
        {"p": progress_id},
    )
    return name
