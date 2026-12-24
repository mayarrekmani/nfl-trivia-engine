"""R612: the walkthrough is remembered per account."""

from fastapi.testclient import TestClient
from test_leaderboard import player


def test_R612_an_account_remembers_the_walkthrough(client: TestClient) -> None:
    web = player(client, "newcomer")
    assert web.get("/progress").json()["howto"] is False
    assert web.post("/progress/howto").json()["howto"] is True
    assert web.get("/progress").json()["howto"] is True
    assert client.post("/progress/howto").status_code == 401
