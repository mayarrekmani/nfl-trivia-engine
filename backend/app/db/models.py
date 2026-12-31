import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

SEASON_TYPE_CHECK = "season_type IN ('REG', 'POST')"


class Base(DeclarativeBase):
    pass


def _now() -> Any:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


class DataImport(Base):
    __tablename__ = "data_imports"
    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str]
    dataset: Mapped[str]
    source_release: Mapped[str | None]
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    imported_at: Mapped[datetime] = _now()
    row_count: Mapped[int | None]


class Player(Base):
    __tablename__ = "players"
    player_id: Mapped[str] = mapped_column(primary_key=True)  # nflverse gsis_id
    display_name: Mapped[str]
    first_name: Mapped[str | None]
    last_name: Mapped[str | None]
    position: Mapped[str | None]
    position_group: Mapped[str | None]
    birth_date: Mapped[date | None] = mapped_column(Date)
    headshot_url: Mapped[str | None]
    first_season: Mapped[int | None]
    last_season: Mapped[int | None]
    active: Mapped[bool] = mapped_column(default=False)


class PlayerBio(Base):
    """A table of its own: the API loads whole player rows, so `players` cannot gain columns."""

    __tablename__ = "player_bio"
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    college: Mapped[str | None]
    draft_year: Mapped[int | None]  # null: undrafted
    draft_round: Mapped[int | None]
    draft_pick: Mapped[int | None]
    height: Mapped[int | None]  # inches
    weight: Mapped[int | None]  # pounds
    jersey_number: Mapped[int | None]
    rookie_season: Mapped[int | None]


class PlayerFame(Base):
    """Loaded from backend/fame/fame.csv by ingest; players without a photo have no row."""

    __tablename__ = "player_fame"
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    fame_score: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    tier: Mapped[str] = mapped_column(String(6))  # easy, medium or hard
    sources: Mapped[str]


class Card(Base):
    """One collectible version of a player (H4), loaded from backend/catalogue/cards.json."""

    __tablename__ = "cards"
    card_id: Mapped[str] = mapped_column(primary_key=True)  # permanent, never deleted
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"), index=True)
    display_name: Mapped[str]
    position: Mapped[str]
    team_at_edition: Mapped[str | None] = mapped_column(ForeignKey("teams.team_id"))
    card_series: Mapped[str] = mapped_column(String(12))  # Base, Peak Season, Legend, Special
    season_year: Mapped[int | None]
    overall_rating: Mapped[int]
    rating_source: Mapped[str] = mapped_column(String(16))  # custom, madden_verified, editorial
    rating_formula_version: Mapped[str] = mapped_column(String(8))
    source_reference: Mapped[str]
    rarity: Mapped[str] = mapped_column(String(10))
    artwork_key: Mapped[str]
    attributes: Mapped[list[Any]] = mapped_column(JSONB)
    inputs: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = _now()
    version: Mapped[int] = mapped_column(default=1)


class CardInventory(Base):
    """A card a player owns (H5): quantity, and where the first copy came from."""

    __tablename__ = "card_inventory"
    __table_args__ = (
        CheckConstraint("quantity >= 1", name="ck_inventory_quantity"),
        CheckConstraint("level BETWEEN 0 AND 3", name="ck_inventory_level"),
    )
    progress_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("player_progress.id"), primary_key=True
    )
    card_id: Mapped[str] = mapped_column(ForeignKey("cards.card_id"), primary_key=True)
    quantity: Mapped[int] = mapped_column(default=1)
    source: Mapped[str] = mapped_column(String(16))  # starter, earned, pack, goal
    level: Mapped[int] = mapped_column(default=0, server_default="0")  # upgrades; H7
    acquired_at: Mapped[datetime] = _now()


class WalletEntry(Base):
    """One coin movement. The balance is the sum of a player's rows; nothing is ever edited."""

    __tablename__ = "wallet_ledger"
    __table_args__ = (
        UniqueConstraint("progress_id", "reason", "ref", name="uq_wallet_ref"),
        Index("ix_wallet_progress_day", "progress_id", "day"),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    progress_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("player_progress.id"))
    amount: Mapped[int]
    reason: Mapped[str] = mapped_column(String(16))
    ref: Mapped[str] = mapped_column(String(64))
    day: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = _now()


class PackOpening(Base):
    """A pack bought with this idempotency key; a replay returns it instead of charging again."""

    __tablename__ = "pack_openings"
    progress_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("player_progress.id"), primary_key=True
    )
    idem_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    pack: Mapped[str] = mapped_column(String(16))
    card_ids: Mapped[list[str]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = _now()


class CardPhoto(Base):
    """A freely licensed photo found by `python -m photos`: a URL and its credit, never a file."""

    __tablename__ = "card_photos"
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    url: Mapped[str]
    author: Mapped[str]
    license: Mapped[str]
    page_url: Mapped[str]
    action: Mapped[bool] = mapped_column(default=False)


class PlayerAlias(Base):
    __tablename__ = "player_aliases"
    __table_args__ = (
        Index("uq_player_alias", "player_id", "normalized", unique=True),
        Index("ix_player_aliases_normalized", "normalized"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"))
    alias: Mapped[str]
    normalized: Mapped[str]


class Team(Base):
    __tablename__ = "teams"
    team_id: Mapped[str] = mapped_column(primary_key=True)  # canonical abbreviation
    name: Mapped[str]
    nickname: Mapped[str | None]
    logo_url: Mapped[str | None]
    color: Mapped[str | None]
    color2: Mapped[str | None]


class PlayerTeamHistory(Base):
    __tablename__ = "player_team_history"
    __table_args__ = (CheckConstraint(SEASON_TYPE_CHECK, name="ck_pth_season_type"),)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    team_id: Mapped[str] = mapped_column(ForeignKey("teams.team_id"), primary_key=True)
    season: Mapped[int] = mapped_column(primary_key=True)
    season_type: Mapped[str] = mapped_column(String(4), primary_key=True)
    games: Mapped[int] = mapped_column(default=0)


class StatColumns:
    """Shared by season and career stats."""

    games: Mapped[int] = mapped_column(default=0)
    passing_tds: Mapped[int] = mapped_column(default=0)
    passing_yards: Mapped[int] = mapped_column(default=0)
    passing_interceptions: Mapped[int] = mapped_column(default=0)
    rushing_tds: Mapped[int] = mapped_column(default=0)
    rushing_yards: Mapped[int] = mapped_column(default=0)
    receptions: Mapped[int] = mapped_column(default=0)
    receiving_tds: Mapped[int] = mapped_column(default=0)
    receiving_yards: Mapped[int] = mapped_column(default=0)
    def_sacks: Mapped[Decimal] = mapped_column(Numeric(6, 1), default=0)  # halves are real
    def_interceptions: Mapped[int] = mapped_column(default=0)
    # Added after v1.0.0: nullable with no default, so inserts work before the migration.
    def_tackles: Mapped[int | None]  # solo, shared and assisted
    def_fumbles_forced: Mapped[int | None]
    fantasy_points_ppr: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))


class PlayerSeasonStats(StatColumns, Base):
    __tablename__ = "player_season_stats"
    __table_args__ = (CheckConstraint(SEASON_TYPE_CHECK, name="ck_pss_season_type"),)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    season: Mapped[int] = mapped_column(primary_key=True)
    season_type: Mapped[str] = mapped_column(String(4), primary_key=True)
    team_id: Mapped[str] = mapped_column(ForeignKey("teams.team_id"), primary_key=True)


class PlayerCareerStats(StatColumns, Base):
    """Cumulative through season_through."""

    __tablename__ = "player_career_stats"
    __table_args__ = (CheckConstraint(SEASON_TYPE_CHECK, name="ck_pcs_season_type"),)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    season_type: Mapped[str] = mapped_column(String(4), primary_key=True)
    season_through: Mapped[int] = mapped_column(primary_key=True)


class Game(Base):
    __tablename__ = "games"
    __table_args__ = (
        CheckConstraint(SEASON_TYPE_CHECK, name="ck_games_season_type"),
        CheckConstraint(
            "game_type IN ('REG', 'WC', 'DIV', 'CON', 'SB')", name="ck_games_game_type"
        ),
    )
    game_id: Mapped[str] = mapped_column(primary_key=True)
    season: Mapped[int]
    season_type: Mapped[str] = mapped_column(String(4))
    game_type: Mapped[str | None] = mapped_column(String(4))
    week: Mapped[int | None]
    game_date: Mapped[date | None] = mapped_column(Date)
    home_team: Mapped[str | None] = mapped_column(ForeignKey("teams.team_id"))
    away_team: Mapped[str | None] = mapped_column(ForeignKey("teams.team_id"))
    home_score: Mapped[int | None]
    away_score: Mapped[int | None]


class Achievement(Base):
    __tablename__ = "achievements"
    player_id: Mapped[str] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    season: Mapped[int] = mapped_column(primary_key=True)
    award: Mapped[str] = mapped_column(primary_key=True)


class GameSession(Base):
    __tablename__ = "game_sessions"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mode: Mapped[str]
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = _now()
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("game_sessions.id"))
    mode: Mapped[str]
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = _now()
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UserAnswer(Base):
    __tablename__ = "user_answers"
    __table_args__ = (
        # one player can be correct only once per question
        Index(
            "uq_accepted_answer",
            "question_id",
            "player_id",
            unique=True,
            postgresql_where=text("result = 'correct'"),
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("questions.id"))
    submitted: Mapped[str]
    player_id: Mapped[str | None] = mapped_column(ForeignKey("players.player_id"))
    result: Mapped[str]
    points: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = _now()


class ShareLink(Base):
    """A finished result anyone with the link may see. Never answers, names or visitor data."""

    __tablename__ = "share_links"
    id: Mapped[str] = mapped_column(String(16), primary_key=True)  # random, unguessable
    mode: Mapped[str]
    day: Mapped[date] = mapped_column(Date)
    score: Mapped[int]
    total: Mapped[int]
    created_at: Mapped[datetime] = _now()


class DailyPuzzle(Base):
    """What everyone plays on one Toronto date; written once."""

    __tablename__ = "daily_puzzles"
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    kind: Mapped[str] = mapped_column(primary_key=True)  # rounds | grid
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = _now()


class UserStats(Base):
    __tablename__ = "user_stats"
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("game_sessions.id"), primary_key=True)
    score: Mapped[int] = mapped_column(default=0)
    streak: Mapped[int] = mapped_column(default=0)
    best_streak: Mapped[int] = mapped_column(default=0)
    correct: Mapped[int] = mapped_column(default=0)
    attempts: Mapped[int] = mapped_column(default=0)


class Account(Base):
    """A username and a password hash. No email or other personal data."""

    __tablename__ = "accounts"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    username: Mapped[str] = mapped_column(String(20))
    skeleton: Mapped[str] = mapped_column(String(20), unique=True)  # refuses look-alike names
    password_hash: Mapped[str]
    created_at: Mapped[datetime] = _now()


class AccountSession(Base):
    __tablename__ = "account_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("accounts.id"), index=True)
    csrf: Mapped[str]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SessionOwner(Base):
    """Which account a game session was started by. A new table, so old rows stay as they are."""

    __tablename__ = "session_owners"
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("game_sessions.id"), primary_key=True)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("accounts.id"), index=True)


class SessionPlayer(Base):
    """The anonymous browser a game session was started by."""

    __tablename__ = "session_players"
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("game_sessions.id"), primary_key=True)
    player: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))


class PlayerProgress(Base):
    """XP and records. `id` is the anonymous browser's secret; account rows never reveal theirs."""

    __tablename__ = "player_progress"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    account_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("accounts.id"), unique=True)
    state: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = _now()


class XpAward(Base):
    """One per paid round: the primary key stops replays, the rows drive caps and tuning."""

    __tablename__ = "xp_awards"
    __table_args__ = (Index("ix_xp_awards_progress_day", "progress_id", "day"),)
    question_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    progress_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("player_progress.id"))
    day: Mapped[date] = mapped_column(Date)
    mode: Mapped[str]
    xp: Mapped[int]
    correct: Mapped[int]
    created_at: Mapped[datetime] = _now()


class Season(Base):
    """One run of season mode. `seed` makes the opponents and league; it never leaves the server."""

    __tablename__ = "seasons"
    __table_args__ = (
        Index("uq_active_season", "progress_id", unique=True,
              postgresql_where=text("status = 'active'")),
    )  # fmt: skip
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    progress_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("player_progress.id"), index=True)
    number: Mapped[int]
    status: Mapped[str] = mapped_column(String(10))  # active, finished, abandoned
    difficulty: Mapped[str] = mapped_column(String(6))
    seed: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = _now()


class SeasonGame(Base):
    """A started game: opponent, lineup and match seed are fixed here; `result` is set once."""

    __tablename__ = "season_games"
    season_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("seasons.id"), primary_key=True)
    game: Mapped[int] = mapped_column(primary_key=True)
    seed: Mapped[str] = mapped_column(String(32))
    opponent: Mapped[dict[str, Any]] = mapped_column(JSONB)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
    trivia: Mapped[dict[str, Any]] = mapped_column(JSONB)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))


class BattleProgress(Base):
    """A player's ladder: best stars per stage, and the battle being played or last played.
    `current` holds the match seed; only parts of it are ever sent."""

    __tablename__ = "battle_progress"
    progress_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("player_progress.id"), primary_key=True
    )
    stars: Mapped[dict[str, int]] = mapped_column(JSONB)
    current: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))


class BattleHand(Base):
    """The five cards an account brings, as another player may meet them."""

    __tablename__ = "battle_hands"
    progress_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("player_progress.id"), primary_key=True
    )
    power: Mapped[float] = mapped_column(index=True)
    cards: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)


class BattleResult(Base):
    """One finished battle against another account: the trophy ladder and the cooldown."""

    __tablename__ = "battle_results"
    __table_args__ = (Index("ix_battle_results_progress", "progress_id", "created_at"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    progress_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("player_progress.id"))
    opponent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))  # they may delete theirs
    result: Mapped[str] = mapped_column(String(4))
    trophies: Mapped[int]
    created_at: Mapped[datetime] = _now()


class DailyPrize(Base):
    """A place at the top of one day's Ultimate Run; the pack opening marks it claimed."""

    __tablename__ = "daily_prizes"
    __table_args__ = (Index("ix_daily_prizes_progress", "progress_id"),)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    progress_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("player_progress.id"), primary_key=True
    )
    rank: Mapped[int]
    created_at: Mapped[datetime] = _now()


class DailyCount(Base):
    """How often something happened on a day. A total and nothing about who (R861)."""

    __tablename__ = "daily_counts"
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    name: Mapped[str] = mapped_column(String(32), primary_key=True)
    n: Mapped[int]


class QuestionReport(Base):
    """A player says a question is wrong. A reason from a fixed list, no free text, once per
    question; a question belongs to one player's session (R928)."""

    __tablename__ = "question_reports"
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True
    )
    reason: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = _now()


class RollcallAttempt(Base):
    """One go at a day's Roll Call list and its result; only the ranked one pays (R1045)."""

    __tablename__ = "rollcall_attempts"
    __table_args__ = (
        Index(
            "uq_rollcall_ranked",
            "progress_id",
            "day",
            unique=True,
            postgresql_where=text("ranked"),
        ),
        Index("ix_rollcall_day", "day", "score"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    progress_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("player_progress.id", ondelete="CASCADE")
    )
    day: Mapped[date] = mapped_column(Date)
    puzzle_id: Mapped[str] = mapped_column(String(64))
    ranked: Mapped[bool]
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    found: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    wrong: Mapped[list[str]] = mapped_column(JSONB)
    correct: Mapped[int]
    score: Mapped[int]
    hint: Mapped[str | None] = mapped_column(String(40))
    paid: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
