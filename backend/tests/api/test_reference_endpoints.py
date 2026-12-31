"""R31, R32: reference endpoints; R2/R37 for search."""

import pytest
from factories import CUTOFF, EMPTY_TEAM, LATEST, PAIR_NAME, TEAMS
from fastapi.testclient import TestClient
from helpers import find_key
from oracle import STAT_COLUMNS, League


def test_R31_R1121_health(client: TestClient) -> None:
    body = client.get("/health").json()
    assert set(body) == {"status", "version", "migration"}  # nothing private
    assert body["status"] == "ok" and body["version"] == "1.9.0" and body["migration"]


def test_R31_random_player_has_details(client: TestClient) -> None:
    r = client.get("/players/random")
    assert r.status_code == 200
    body = r.json()
    for k in ("name", "position", "headshot_url", "active", "first_season", "last_season"):
        assert k in body


@pytest.mark.parametrize("status,active", [("active", True), ("retired", False)])
def test_R7_R31_random_player_status_filter(client: TestClient, status: str, active: bool) -> None:
    for _ in range(15):
        body = client.get("/players/random", params={"status": status, "position": "QB"}).json()
        assert body["active"] is active
        assert body["position"] == "QB"


def test_R31_random_player_rejects_bad_status(client: TestClient) -> None:
    assert client.get("/players/random", params={"status": "nope"}).status_code == 422


def test_R31_player_detail_has_teams_and_separate_career_totals(
    client: TestClient, league: League
) -> None:
    pid = next(
        p
        for p, v in league.players.items()
        if v["position_group"] == "WR" and v["active"] and v["first_season"] < 2020
    )
    r = client.get(f"/players/{pid}")
    assert r.status_code == 200
    body = r.json()
    assert pid in (body.get("player_id"), body.get("id"))
    for k in ("name", "position", "birth_date", "headshot_url", "active", "first_season"):
        assert k in body
    assert body["last_season"] == LATEST
    assert body["teams"]
    totals = find_key(body, "career")
    assert {k.upper() for k in totals} >= {"REG", "POST"}


def test_R29_R31_career_totals_keep_reg_and_post_separate(
    client: TestClient, league: League
) -> None:
    pid = next(
        p
        for p, v in league.players.items()
        if v["position_group"] == "WR" and any(t == "POST" for _, t, _ in league._idx.get(p, []))
    )
    totals = find_key(client.get(f"/players/{pid}").json(), "career")
    by = {k.upper(): v for k, v in totals.items()}
    reg = league.value(pid, "receiving_yards", 1999, LATEST, False)
    post = league.value(pid, "receiving_yards", 1999, LATEST, True) - reg
    assert post > 0
    assert str(by["REG"]["receiving_yards"]) == str(int(reg))
    assert str(by["POST"]["receiving_yards"]) == str(int(post))


def test_R31_unknown_player_is_404(client: TestClient) -> None:
    r = client.get("/players/00-9999999")
    assert r.status_code == 404
    assert "detail" in r.json()


def test_R32_teams_and_random_team(client: TestClient) -> None:
    body = client.get("/teams").json()
    ids = {t["team_id"] for t in body}
    assert ids == {*TEAMS, EMPTY_TEAM}
    assert client.get("/teams/random").json()["team_id"] in ids


def test_R32_categories_keys_labels_and_positions(client: TestClient) -> None:
    cats = client.get("/stats/categories").json()
    assert {c["key"] for c in cats} <= set(STAT_COLUMNS)
    assert {"def_sacks", "def_interceptions", "passing_yards", "receiving_yards"} <= {
        c["key"] for c in cats
    }
    for c in cats:
        assert c["label"] and "unit" in c
        groups = set(c.get("position_groups") or c.get("positions"))
        if c["key"].startswith("passing"):
            assert groups == {"QB"}
        if c["key"] == "def_sacks":
            assert groups == {"DL", "LB"}
        if c["key"] == "def_interceptions":
            assert groups == {"DB", "LB"}


def test_R32_meta(client: TestClient) -> None:
    m = client.get("/meta").json()
    assert find_key(m, "cutoff") == CUTOFF
    assert find_key(m, "difficult")
    assert find_key(m, "position")
    assert str(LATEST) in str(find_key(m, "season"))
    assert "test-release-1" in str(m)


def test_R2_search_limits_keys_and_accents(client: TestClient) -> None:
    assert client.get("/players/search", params={"q": "a"}).status_code == 422
    rows = client.get("/players/search", params={"q": "Jay"}).json()
    assert 1 <= len(rows) <= 8
    for row in rows:
        assert set(row) == {"player_id", "name", "position", "first_season", "last_season"}
    found = client.get("/players/search", params={"q": "nunez"}).json()
    assert found and all("N" in r["name"] for r in found)
    pair = client.get("/players/search", params={"q": PAIR_NAME}).json()
    assert len({r["player_id"] for r in pair if r["name"] == PAIR_NAME}) == 2
