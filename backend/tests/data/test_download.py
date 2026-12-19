import pandas as pd
import pytest

from ingest import download as dl


def test_R28_R30_failed_download_leaves_raw_files_and_provenance(tmp_path, monkeypatch):
    version = {"n": 1}
    failing: set[str] = set()

    def pull(name, seasons):
        if name in failing:
            raise OSError("network")
        return pd.DataFrame({"v": [version["n"]]})

    monkeypatch.setattr(dl, "RAW", tmp_path)
    monkeypatch.setattr(dl, "_pull", pull)
    monkeypatch.setattr(dl, "source_timestamp", lambda tag: f"t{version['n']}")
    monkeypatch.setattr(dl.nflreadpy, "get_current_season", lambda: 2000)

    dl.download()
    version["n"] = 2
    failing.add("schedules")
    with pytest.raises(OSError):
        dl.download()
    frames, meta = dl.read_raw()
    assert {int(f.v[0]) for f in frames.values()} == {1}
    assert {m["source_updated_at"] for m in meta.values()} == {"t1"}

    failing.clear()
    dl.download()
    frames, meta = dl.read_raw()
    assert {int(f.v[0]) for f in frames.values()} == {2}
    assert {m["source_updated_at"] for m in meta.values()} == {"t2"}
