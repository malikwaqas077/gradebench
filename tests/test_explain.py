from datetime import datetime, timezone

from gradebench import store
from gradebench.explain import explain

REPORT = {
    "subgrades": {"centring": 3, "corners": 10, "edges": 10, "surface": 10},
    "margins": {"left_pct": 80.4, "right_pct": 19.6, "top_pct": 60.3, "bottom_pct": 39.7},
    "suggested_grade": 10,
    "qualifier": "OC",
    "match": {"name": "Quiet Lantern"},
    "ocr": {"text": "Quiet Lantern"},
}


def test_offline_note_when_there_is_no_key(tmp_path, monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    out = explain(REPORT, tmp_path / "reviews.sqlite", cap=40)
    assert out["source"] == "offline"
    assert "Quiet Lantern" in out["text"]
    assert "not an Ace grade" in out["text"]


def test_daily_cap_keeps_the_offline_note(tmp_path):
    path = tmp_path / "reviews.sqlite"
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    store.record_call(path, day)
    out = explain(REPORT, path, cap=1, poster=lambda _prompt: "should not be used")
    assert out["source"] == "offline"
    assert out["reason"] == "daily cap"


def test_model_note_is_counted(tmp_path):
    path = tmp_path / "reviews.sqlite"
    out = explain(REPORT, path, cap=40, poster=lambda _prompt: "Look at the centring first.")
    assert out["source"] == "model"
    assert out["text"] == "Look at the centring first."
    assert out["calls_today"] == 1
