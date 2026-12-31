from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
# Phase 2 additions, each off until its tables exist (docs/DEPLOY-STEPS.md)
FEATURES = (
    "defense", "detective", "dreamteam", "grid", "daily", "accounts",
    "arcade", "dreamspin", "endless", "avatar", "quests", "cards", "connections", "challenges2",
    "difficulty", "ultimate", "packs", "squad", "season", "battles", "pvp",
    "rollcall",
)  # fmt: skip
# "all" stays what it meant when the live site set it: Phase 3 names need tables first
IN_ALL = FEATURES[:6]


APP_NAME = "4th & Knowledge"
APP_VERSION = "1.9.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    database_url: str = "postgresql+psycopg://trivia:trivia@localhost:5433/trivia"
    cors_origins: str = "http://localhost:3000"
    rate_limit: bool = True
    # Header the host sets to the visitor's address. Empty: use the connection's own address.
    client_ip_header: str = ""
    # Shared with the website's server, which forwards signed-in requests and the visitor address.
    proxy_secret: str = ""
    milestone_chance: float = 0.25  # roulette rounds that ask a single-season milestone
    surprise_chance: float = 0.08  # Phase 3 bonus rounds; 0 in tests
    rollcall_file: str = ""  # tests play lists about their made-up league
    features: str = ""  # names from FEATURES, "all" (v1.1.0) or "everything"

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, v: str) -> str:
        # Hosts such as Render supply plain postgresql:// (or legacy postgres://).
        for prefix in ("postgresql://", "postgres://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix) :]
        return v

    def enabled(self, feature: str) -> bool:
        names = [f.strip() for f in self.features.split(",")]
        return feature in names or "everything" in names or ("all" in names and feature in IN_ALL)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
