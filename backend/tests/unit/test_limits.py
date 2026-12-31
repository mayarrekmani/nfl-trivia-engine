"""Rate limiting (production hardening after v1.0.0)."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import limits
from app.config import settings
from app.main import app as real_app

ORIGIN = {"Origin": "http://localhost:3000"}


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[float]]:
    now = [600.0]
    monkeypatch.setattr(limits.time, "time", lambda: now[0])
    monkeypatch.setattr(settings, "rate_limit", True)
    monkeypatch.setattr(settings, "client_ip_header", "CF-Connecting-IP")
    monkeypatch.setattr(limits, "NEW_ROUNDS_PER_MINUTE", 2)
    monkeypatch.setattr(limits, "OTHER_PER_MINUTE", 3)
    yield now


@pytest.fixture
def client(clock: list[float]) -> TestClient:
    app = FastAPI()
    app.add_middleware(limits.RateLimit)

    @app.post("/game/generate")
    @app.get("/teams")
    @app.get("/health")
    def ok() -> str:
        return "ok"

    return TestClient(app)


def codes(
    c: TestClient, method: str, path: str, n: int, ip: str = "1.1.1.1", **h: str
) -> list[int]:
    headers = {"CF-Connecting-IP": ip, **h}
    return [c.request(method, path, headers=headers).status_code for _ in range(n)]


def test_limit_refuses_then_recovers_next_minute(client: TestClient, clock: list[float]) -> None:
    clock[0] = 615.0
    assert codes(client, "POST", "/game/generate", 3) == [200, 200, 429]
    r = client.post("/game/generate", headers={"CF-Connecting-IP": "1.1.1.1"})
    assert r.headers["retry-after"] == "45"
    assert r.json() == {"detail": "Too many requests. Wait a minute, then try again."}
    clock[0] = 660.0
    assert codes(client, "POST", "/game/generate", 1) == [200]


def test_R1121_play_does_not_use_up_the_health_count(client: TestClient) -> None:
    assert codes(client, "GET", "/teams", 4)[-1] == 429
    assert codes(client, "GET", "/health", 4) == [200, 200, 200, 429]


def test_new_rounds_and_other_calls_have_separate_limits(client: TestClient) -> None:
    assert codes(client, "POST", "/game/generate", 3)[-1] == 429
    assert codes(client, "GET", "/teams", 4) == [200, 200, 200, 429]


def test_one_visitor_does_not_block_another(client: TestClient) -> None:
    assert codes(client, "GET", "/teams", 4)[-1] == 429
    assert codes(client, "GET", "/teams", 1, ip="2.2.2.2") == [200]


def test_changing_forwarded_for_or_ipv6_suffix_does_not_dodge_the_limit(client: TestClient) -> None:
    for i in range(3):
        codes(client, "GET", "/teams", 1, **{"X-Forwarded-For": f"9.9.9.{i}"})
        codes(client, "GET", "/teams", 1, ip=f"2001:db8::{i}")
    assert codes(client, "GET", "/teams", 1) == [429]
    assert codes(client, "GET", "/teams", 1, ip="2001:db8::ffff") == [429]
    assert codes(client, "GET", "/teams", 1, ip="2001:db8:0:1::1") == [200]


def test_header_is_ignored_unless_configured(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "client_ip_header", "")
    assert [codes(client, "GET", "/teams", 1, ip=f"3.3.3.{i}")[0] for i in range(4)][-1] == 429


def test_the_game_api_is_limited_and_the_browser_can_read_the_refusal(clock: list[float]) -> None:
    with TestClient(real_app) as c:
        rs = [c.post("/game/generate", json={}, headers=ORIGIN) for _ in range(3)]
    assert [r.status_code for r in rs] == [422, 422, 429]
    assert rs[-1].headers["access-control-allow-origin"] == ORIGIN["Origin"]
