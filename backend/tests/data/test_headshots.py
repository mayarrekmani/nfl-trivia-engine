import httpx
import pandas as pd
import pytest

from ingest import headshots as hs

HOST = "https://img.test/f_auto,q_auto/"


@pytest.fixture
def host(tmp_path, monkeypatch):
    """A fake image host: h* links share the helmet picture, gone is a 404, down times out."""
    calls: list[str] = []

    def answer(req: httpx.Request) -> httpx.Response:
        name = req.url.path.rsplit("/", 1)[1]
        calls.append(name)
        assert req.method == "HEAD"
        if name == "down":
            raise httpx.ConnectTimeout("down")
        if name == "blocked":
            return httpx.Response(403)
        if name == "gone":
            return httpx.Response(404)
        etag = "helmet" if name.startswith("h") else name
        return httpx.Response(200, headers={"etag": etag, "content-type": "image/png"})

    real = httpx.Client
    monkeypatch.setattr(hs, "RAW", tmp_path)
    monkeypatch.setattr(
        hs.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(answer), **kw)
    )
    return calls


def raw(names: list[str], no_stats: tuple[str, ...] = ()) -> dict[str, pd.DataFrame]:
    return {
        "players": pd.DataFrame({"gsis_id": names, "headshot": [HOST + n for n in names]}),
        "stats": pd.DataFrame({"player_id": [n for n in names if n not in no_stats]}),
    }


def test_R6_placeholder_and_broken_links_are_cleared(host):
    names = [f"h{i}" for i in range(20)] + ["real1", "real2", "gone", "bench"]
    r = raw(names, no_stats=("bench",))
    hs.verify(r, offline=False)
    kept = r["players"].headshot.dropna().tolist()
    assert kept == [f"https://img.test/f_auto,q_auto,w_480/real{i}" for i in (1, 2)]
    assert "bench" not in host


def test_R6_results_are_cached_and_offline_needs_them(host):
    names = [f"h{i}" for i in range(20)] + ["real1"]
    with pytest.raises(hs.HeadshotCheckFailed, match="without --offline"):
        hs.verify(raw(names), offline=True)
    hs.verify(raw(names), offline=False)
    host.clear()
    r = raw(names)
    hs.verify(r, offline=True)
    assert host == [] and r["players"].headshot.notna().sum() == 1


@pytest.mark.parametrize("failure", ["down", "blocked"])
def test_R6_unreachable_or_blocking_host_stops_the_import(host, failure):
    with pytest.raises(hs.HeadshotCheckFailed, match="no answer"):
        hs.verify(raw(["real1", failure]), offline=False)
