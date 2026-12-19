import json
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient

STAT_MODES = ("statistical_roulette", "random_generator")
DIFFICULTIES = ("easy", "medium", "hard", "expert")
MIN_ANSWERS = {
    "statistical_roulette": {"easy": 15, "medium": 8, "hard": 3, "expert": 1},
    "random_generator": {"easy": 5, "medium": 3, "hard": 2, "expert": 1},
}


def post(client: TestClient, path: str, expect: int | tuple[int, ...] = 201, **body: Any) -> Any:
    r = client.post(path, json=body)
    ok = (expect,) if isinstance(expect, int) else expect
    assert r.status_code in ok, f"{path} {body} -> {r.status_code} {r.text}"
    return r.json()


def generate(client: TestClient, **body: Any) -> dict[str, Any]:
    return post(client, "/game/generate", **body)


def validate(client: TestClient, challenge_id: str, **answer: Any) -> dict[str, Any]:
    return post(client, "/game/validate", expect=200, challenge_id=challenge_id, **answer)


def reveal(client: TestClient, challenge_id: str) -> dict[str, Any]:
    return post(client, "/game/reveal", expect=200, challenge_id=challenge_id)


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def dump(body: Any) -> str:
    return json.dumps(body, ensure_ascii=False, default=str)


def entry_id(e: dict[str, Any]) -> str:
    return e["player_id"]


def find_key(d: dict[str, Any], part: str) -> Any:
    for k, v in d.items():
        if part in k:
            return v
    raise AssertionError(f"no key containing {part!r} in {sorted(d)}")


def stat_settings(mode: str = "statistical_roulette", **kw: Any) -> dict[str, Any]:
    return {"mode": mode} | kw


class Clock:
    def __init__(self) -> None:
        self.t = datetime(2025, 6, 1, 12, 0, 0, tzinfo=UTC)

    def advance(self, seconds: float) -> None:
        self.t += timedelta(seconds=seconds)

    def set(self, t: datetime) -> None:
        self.t = t
