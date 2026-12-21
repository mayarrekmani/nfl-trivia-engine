from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
# Phase 2 additions, each off until its tables exist (docs/DEPLOY-STEPS.md)
FEATURES = (
    "defense", "detective", "dreamteam", "grid", "daily", "progressive", "accounts",
    "arcade", "dreamspin", "endless", "avatar", "quests", "cards", "connections", "challenges2",
)  # fmt: skip


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    database_url: str = "postgresql+psycopg://trivia:trivia@localhost:5433/trivia"
    cors_origins: str = "http://localhost:3000"
    rate_limit: bool = True
    # Header the host sets to the visitor's address. Empty: use the connection's own address.
    client_ip_header: str = ""
    # Shared with the website's server, which forwards signed-in requests and the visitor address.
    proxy_secret: str = ""
    features: str = ""  # comma-separated names from FEATURES, or "all"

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
        return "all" in names or feature in names

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
