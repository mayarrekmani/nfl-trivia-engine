import uuid
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts import service
from app.config import settings
from app.db.models import (
    Account,
    AccountSession,
    GameSession,
    Question,
    SessionOwner,
    UserAnswer,
    UserStats,
)
from app.engine import clock
from app.limits import AUTH_PER_MINUTE
from app.main import app

PASSWORD = "correct horse battery"
PAGE = {"x-requested-with": "nfl-trivia"}


@pytest.fixture(autouse=True)
def forget_failures() -> None:
    service._fails.clear()


@pytest.fixture
def web(client: TestClient) -> TestClient:
    """A browser: https, so Secure cookies come back."""
    return TestClient(app, base_url="https://testserver")


def signup(web: TestClient, name: str, password: str = PASSWORD):
    return web.post("/account/signup", json={"username": name, "password": password}, headers=PAGE)


def login(web: TestClient, name: str, password: str = PASSWORD):
    return web.post("/account/login", json={"username": name, "password": password}, headers=PAGE)


def signed(web: TestClient, name: str = "Player_One") -> dict[str, str]:
    r = signup(web, name)
    assert r.status_code == 201, r.text
    return {"x-csrf-token": r.json()["csrf"]}


def test_R62_sign_up_log_out_and_log_in_again(web: TestClient, db: Session) -> None:
    csrf = signed(web)
    assert web.get("/account/me").json()["username"] == "Player_One"
    stored = db.scalars(select(Account)).one()
    assert stored.password_hash.startswith("$argon2id$") and PASSWORD not in stored.password_hash
    assert web.post("/account/logout", headers=csrf).status_code == 204
    assert web.get("/account/me").status_code == 401
    assert login(web, "player_one").status_code == 200
    assert login(web, "player_one", "not the password").status_code == 401
    assert login(web, "nobody_here").json() == {"detail": "Wrong username or password."}


def test_R62_change_password_ends_other_sessions(web: TestClient) -> None:
    csrf = signed(web)
    other = TestClient(app, base_url="https://testserver")
    assert login(other, "Player_One").status_code == 200
    body = {"password": "wrong password", "new_password": "a brand new password"}
    assert web.post("/account/password", json=body, headers=csrf).status_code == 403
    body["password"] = PASSWORD
    assert web.post("/account/password", json=body, headers=csrf).status_code == 200
    assert web.get("/account/me").status_code == 200
    assert other.get("/account/me").status_code == 401
    assert login(other, "Player_One").status_code == 401
    assert login(other, "Player_One", "a brand new password").status_code == 200


def test_R62_delete_removes_everything_of_that_player(web: TestClient, db: Session) -> None:
    def count(model: type) -> int:
        return db.scalar(select(func.count()).select_from(model)) or 0

    csrf = signed(web)
    r = web.post("/game/generate", json={"mode": "player_identification"}, headers=csrf)
    web.post("/game/validate", json={"challenge_id": r.json()["challenge_id"], "answer": "a b"})
    tables = (Account, AccountSession, SessionOwner, GameSession, Question, UserStats)
    assert all(count(t) for t in tables)
    assert (
        web.post("/account/delete", json={"password": "nope nope"}, headers=csrf).status_code == 403
    )
    assert web.post("/account/delete", json={"password": PASSWORD}, headers=csrf).status_code == 204
    assert [count(t) for t in (*tables, UserAnswer)] == [0] * 7
    assert web.get("/account/me").status_code == 401
    assert signup(web, "Player_One").status_code == 201


def test_R63_the_cookie_is_locked_down_and_only_a_hash_is_stored(
    web: TestClient, db: Session
) -> None:
    r = signup(web, "Cookie_Fan")
    cookie = r.headers["set-cookie"].lower()
    for flag in ("httponly", "secure", "samesite=lax", "path=/", "max-age"):
        assert flag in cookie
    token = web.cookies["sid"]
    assert db.scalars(select(AccountSession.token_hash)).one() == service.digest(token) != token


def test_R63_forged_requests_are_refused(web: TestClient, db: Session) -> None:
    csrf = signed(web)
    for headers in ({}, {"x-csrf-token": "guess"}):
        assert web.post("/account/logout", headers=headers).status_code == 403
        r = web.post("/account/delete", json={"password": PASSWORD}, headers=headers)
        assert r.status_code == 403
    # sign-in needs a header another site cannot send, and a game started without the token
    # is anonymous
    assert (
        web.post("/account/login", json={"username": "a", "password": PASSWORD}).status_code == 403
    )
    web.post("/game/generate", json={"mode": "player_identification"})
    assert db.scalar(select(func.count()).select_from(SessionOwner)) == 0
    assert web.get("/account/me", headers=csrf).status_code == 200


def test_R63_a_planted_session_is_never_adopted(web: TestClient) -> None:
    web.cookies.set("sid", "chosen-by-an-attacker")
    assert web.get("/account/me").status_code == 401
    web.cookies.clear()
    csrf = signed(web)
    first = web.cookies["sid"]
    login(web, "Player_One")
    assert web.cookies["sid"] not in (first, "chosen-by-an-attacker")
    thief = TestClient(app, base_url="https://testserver", cookies={"sid": first})
    assert thief.get("/account/me", headers=csrf).status_code == 401


def test_R63_sessions_expire(web: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    signed(web)
    later = clock.now() + service.SESSION_LIFE + timedelta(minutes=1)
    monkeypatch.setattr(clock, "now", lambda: later)
    assert web.get("/account/me").status_code == 401


@pytest.mark.parametrize(
    "name",
    ["ab", "a" * 21, "has space", "<script>", "'; drop table accounts;--", "admin", "Adm1n_1",
     "official_nfl", "sh1thead", "F_U_C_K"],
)  # fmt: skip
def test_R64_bad_usernames_are_refused(web: TestClient, name: str) -> None:
    assert signup(web, name).status_code == 422


def test_R64_look_alike_names_are_taken(web: TestClient) -> None:
    assert signup(web, "Joe_Cool").status_code == 201
    for twin in ("joecool", "J0eC00l", "JOE_COOl"):
        assert signup(web, twin).status_code == 409, twin
    assert login(web, "J0eC00l").status_code == 401  # a twin does not sign in as the original


def test_R64_injection_is_harmless(web: TestClient) -> None:
    signed(web)
    assert login(web, "' OR '1'='1", "' OR '1'='1").status_code == 401
    assert web.get("/account/me").status_code == 200


def test_R64_guessing_a_password_is_stopped(web: TestClient) -> None:
    signed(web)
    for _ in range(service.MAX_FAILS):
        assert login(web, "Player_One", "wrong password").status_code == 401
    assert login(web, "Player_One").status_code == 429


def test_R64_one_address_gets_few_sign_ins(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "rate_limit", True)
    monkeypatch.setattr(settings, "proxy_secret", "shared")
    head = PAGE | {"x-proxy-secret": "shared", "x-visitor-ip": f"10.0.{uuid.uuid4().int % 250}.9"}
    body = {"username": "nobody", "password": PASSWORD}
    codes = [web.post("/account/login", json=body, headers=head).status_code
             for _ in range(AUTH_PER_MINUTE + 1)]  # fmt: skip
    assert codes[-1] == 429 and codes[0] == 401
    # the forwarded address counts only with the secret
    other = head | {"x-visitor-ip": "10.9.9.9"}
    body = {"username": "somebody", "password": PASSWORD}
    assert web.post("/account/login", json=body, headers=other).status_code == 401


def test_R62_off_without_the_feature(web: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert signup(web, "Player_One").status_code == 404
    assert web.get("/boards").status_code == 404
