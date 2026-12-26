"""Explicit request and response models: a field that is not listed here cannot leave the API."""

import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictInt, model_validator

Mode = Literal["player_identification", "statistical_roulette", "random_generator"]
# modes with their own endpoints; /game/generate does not accept them
AnyMode = (
    Mode
    | Literal[
        "career_detective",
        "dream_team",
        "grid",
        "daily",
        "endless",
        "grid_cell",
        "connections",
        "milestone",
    ]
)
Difficulty = Literal["easy", "medium", "hard", "expert", "random"]
RoundType = Literal["single", "unlimited", "timed"]
Status = Literal["any", "active", "retired"]


class SettingsIn(BaseModel):
    mode: Mode | None = None
    difficulty: Difficulty | None = None
    round_type: RoundType | None = None
    time_limit_seconds: Annotated[int | None, Field(ge=15, le=300)] = None
    include_postseason: bool | None = None
    season_range: tuple[int, int] | None = None
    randomize_team: bool | None = None
    player_status: Status | None = None


class SettingsOut(BaseModel):
    mode: AnyMode
    difficulty: Difficulty
    round_type: RoundType
    time_limit_seconds: int
    include_postseason: bool
    season_range: tuple[int, int]
    randomize_team: bool
    player_status: Status


def _clean(v: str) -> str:
    """No NUL or lone surrogates: the database cannot store them."""
    if "\x00" in v or any("\ud800" <= c <= "\udfff" for c in v):
        raise ValueError("invalid character")
    return v


Clean = Annotated[str, AfterValidator(_clean), Field(max_length=100)]


class Keep(BaseModel):
    """Wheels to leave unchanged; unknown keys are rejected."""

    model_config = ConfigDict(extra="forbid")
    team: Clean | None = None
    position: Clean | None = None
    season: StrictInt | None = None
    category: Clean | None = None
    difficulty: Clean | None = None
    player: Clean | None = None


class GenerateIn(SettingsIn):
    session_id: uuid.UUID | None = None
    keep: Keep = Field(default_factory=Keep)
    avoid: Keep = Field(default_factory=Keep)  # same keys; the new challenge must not use them
    ahead: bool = False  # prepare the next round now, send nothing about it

    @model_validator(mode="after")
    def _disjoint(self) -> GenerateIn:
        for k in Keep.model_fields:
            if getattr(self.keep, k) is not None and getattr(self.keep, k) == getattr(
                self.avoid, k
            ):
                raise ValueError(f"{k} is in both keep and avoid")
        return self


class NextIn(BaseModel):
    session_id: uuid.UUID


class StatsOut(BaseModel):
    score: int
    streak: int
    best_streak: int
    correct: int
    attempts: int


class SessionOut(BaseModel):
    session_id: uuid.UUID
    settings: SettingsOut
    stats: StatsOut


class HistoryAnswer(BaseModel):
    submitted: str
    result: str
    points: int


class HistoryRound(BaseModel):
    challenge_id: uuid.UUID
    mode: str
    prompt: str
    difficulty: str
    created_at: datetime
    status: Literal["open", "finished"]
    points: int
    answers: list[HistoryAnswer]


class SessionDetail(SessionOut):
    history: list[HistoryRound]


class ReferencePlayer(BaseModel):
    player_id: str
    name: str
    value: int | float


class TeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    team_id: str
    name: str
    nickname: str | None
    logo_url: str | None = None
    color: str | None
    color2: str | None


class ChallengeTeam(BaseModel):
    team_id: str
    name: str
    nickname: str | None
    color: str | None
    color2: str | None


class Clue(BaseModel):
    kind: str
    title: str
    lines: list[str]
    image: str | None = None


class Face(BaseModel):
    name: str
    headshot_url: str | None


class Challenge(BaseModel):
    challenge_id: uuid.UUID
    session_id: uuid.UUID
    mode: AnyMode
    prompt: str
    rules_text: str
    difficulty: Literal["easy", "medium", "hard", "expert"]
    round_type: RoundType
    surprise: str | None = None
    created_at: datetime
    starts_at: datetime
    ends_at: datetime | None
    server_now: datetime
    attempts_left: int | None
    # statistical modes
    stat_category: str | None = None
    scope: Literal["career", "season"] | None = None
    season: int | None = None
    threshold: int | float | None = None
    team: ChallengeTeam | None = None
    position: str | None = None
    reference_player: ReferencePlayer | None = None
    eligible_count: int | None = None
    season_range: tuple[int, int] | None = None
    season_cutoff: int | None = None
    include_postseason: bool | None = None
    provenance: dict[str, Any] | None = None
    # player identification
    headshot_url: str | None = None
    choices: list[str] | None = None  # easy: four names, one right
    # career detective: only the clues released so far
    clues: list[Clue] | None = None
    # connections: who they are and what might link them
    players: list[Face] | None = None
    options: list[str] | None = None


class ValidateIn(BaseModel):
    challenge_id: uuid.UUID
    answer: Clean | None = None
    player_id: Annotated[Clean, Field(max_length=40)] | None = None

    @model_validator(mode="after")
    def _one(self) -> ValidateIn:
        if not (self.answer and self.answer.strip()) and not self.player_id:
            raise ValueError("answer or player_id is required")
        return self


class RevealIn(BaseModel):
    challenge_id: uuid.UUID


class ReportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")  # no free text reaches the database
    challenge_id: uuid.UUID
    reason: Literal["wrong_answer", "bad_photo", "unclear", "other"]


class PlayerRef(BaseModel):
    player_id: str
    name: str
    position: str | None


class PickRef(PlayerRef):
    """A player the caller has put in a lineup, with the picture to show."""

    picture: str | None = None
    credit: str | None = None
    credit_url: str | None = None
    card_id: str | None = None


class TeamSeason(BaseModel):
    season: int
    season_type: str
    team_id: str
    games: int


class PlayerDetail(BaseModel):
    player_id: str
    name: str
    position: str | None
    birth_date: date | None
    headshot_url: str | None  # the NFL headshot, else a Commons portrait with its credit
    credit: str | None = None
    credit_url: str | None = None
    active: bool
    first_season: int | None
    last_season: int | None
    teams: list[TeamSeason]
    career: dict[str, dict[str, int | float]]


class PlayerHit(BaseModel):
    player_id: str
    name: str
    position: str | None
    first_season: int | None
    last_season: int | None


class AnswerRow(BaseModel):
    player_id: str
    name: str
    value: int | float
    points: int | None = None


class Reveal(BaseModel):
    player: PlayerDetail | None = None
    accepted: list[AnswerRow] | None = None
    eligible: list[AnswerRow] | None = None
    eligible_count: int | None = None
    connection: str | None = None


class ValidateOut(BaseModel):
    result: Literal["correct", "incorrect", "duplicate", "unknown_player", "expired"]
    message: str
    points: int
    stats: StatsOut
    attempts_left: int | None
    round_over: bool
    player: PlayerRef | None = None
    value: int | float | None = None
    played_for_team: bool | None = None
    reveal: Reveal | None = None


class CategoryOut(BaseModel):
    key: str
    label: str
    unit: str
    position_groups: list[str]


class MetaOut(BaseModel):
    seasons: list[int]
    default_cutoff: int
    data_release: str | None
    imported_at: datetime | None
    position_groups: list[str]
    difficulties: list[str]
    features: list[str]


class LeaderEntry(BaseModel):
    rank: int
    mode: str
    score: int
    best_streak: int
    correct: int
    attempts: int
    created_at: datetime
