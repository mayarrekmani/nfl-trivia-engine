from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[3] / ".github/workflows/keepalive.yml"


def test_R1122_keepalive_pings_every_ten_minutes_without_secrets():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert 'cron: "*/10 * * * *"' in text
    assert "vars.KEEPALIVE_URLS" in text and "secrets." not in text
    assert "--max-time" in text and "permissions: {}" in text
    assert "KEEPALIVE_URLS is not set: nothing to do." in text
