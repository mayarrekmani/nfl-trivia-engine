import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.deps import require
from app.config import FEATURES, settings


def test_R42_off_feature_answers_404(monkeypatch: pytest.MonkeyPatch) -> None:
    app = FastAPI()
    app.get("/x", dependencies=[Depends(require("grid"))])(lambda: 1)
    monkeypatch.setattr(settings, "features", "")
    assert TestClient(app).get("/x").status_code == 404
    monkeypatch.setattr(settings, "features", "detective, grid")
    assert TestClient(app).get("/x").status_code == 200


def test_R42_meta_lists_only_enabled_features(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "features", "")
    assert client.get("/meta").json()["features"] == []
    monkeypatch.setattr(settings, "features", "all")
    assert client.get("/meta").json()["features"] == list(FEATURES)
