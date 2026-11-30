import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
from app.services import activity_log
from app.services.db_service import db_service


@pytest.fixture
def client():
    c = TestClient(app)
    c.headers.update({"X-Admin-PIN": settings.admin_pin})
    return c


def _latest(action, search=""):
    return [r for r in db_service.get_activity_logs(days=1, limit=50, search=search, action_type=action)]


def test_fmt_value_and_secrets():
    assert activity_log.fmt_value(True) == "on"
    assert activity_log.fmt_value("false") == "off"
    assert activity_log.fmt_value("") == "(empty)"
    assert activity_log.fmt_value(["a", "b"]) == "a, b"
    assert len(activity_log.fmt_value("x" * 500)) == activity_log.MAX_VALUE
    assert activity_log.is_secret("event_passcode") and activity_log.is_secret("admin_pin")
    assert not activity_log.is_secret("event_name")


def test_format_local_uses_event_timezone():
    # 04:24 UTC on 29 Nov is 11:24 PM on 28 Nov in America/New_York (EST)
    assert activity_log.format_local("2026-11-29T04:24:00+00:00") == "Nov 28, 2026 11:24 PM"
    assert activity_log.format_local("2026-11-29T16:05:00") == "Nov 29, 2026 11:05 AM"


def test_feature_toggle_logs_before_after_friendly(client):
    before = client.get("/api/admin/settings").json().get("signup_enabled")
    target = not (str(before).lower() == "true" if not isinstance(before, bool) else before)
    try:
        assert client.put("/api/admin/settings", json={"settings": {"signup_enabled": target}}).status_code == 200
        rows = _latest("feature_toggle", "Sign-ups open")
        assert rows, "feature toggle not logged"
        row = rows[0]
        assert row["summary"].startswith("Switched feature: Sign-ups open: ")
        assert ("→ on" if target else "→ off") in row["summary"]
        assert row["source"] == "admin" and row["role"] == "admin"
    finally:
        client.put("/api/admin/settings", json={"settings": {"signup_enabled": not target}})


def test_setting_change_logs_old_and_new_and_hides_passcode(client):
    tag = uuid.uuid4().hex[:6]
    assert client.put("/api/admin/settings", json={"settings": {"event_venue": f"Hall {tag}"}}).status_code == 200
    assert client.put("/api/admin/settings", json={"settings": {"event_passcode": f"secret{tag}"}}).status_code == 200
    rows = _latest("setting_change", f"Hall {tag}")
    assert rows and rows[0]["summary"].startswith("Changed setting: Venue: ") and f"→ Hall {tag}" in rows[0]["summary"]
    pass_rows = [r for r in _latest("setting_change", "Event passcode")]
    assert pass_rows
    assert f"secret{tag}" not in pass_rows[0]["summary"] + pass_rows[0]["details"]
    client.put("/api/admin/settings", json={"settings": {"event_passcode": ""}})


def test_unchanged_setting_is_not_logged(client):
    tag = uuid.uuid4().hex[:6]
    client.put("/api/admin/settings", json={"settings": {"event_venue": f"Same {tag}"}})
    n = len(_latest("setting_change", f"Same {tag}"))
    client.put("/api/admin/settings", json={"settings": {"event_venue": f"Same {tag}"}})
    assert len(_latest("setting_change", f"Same {tag}")) == n


def test_console_actions_and_exports_are_logged(client):
    name = f"Logtest {uuid.uuid4().hex[:6]}"
    r = client.post("/api/signup", json={"performer_name": name, "contact_info": "555-222-3333", "age_group": "Senior",
                                         "performances": [{"performance_type": "Solo", "song_title": "Log Song",
                                                           "movie_name": "M", "is_acoustic": False}]})
    assert r.status_code == 200
    entry = next(p["entry_id"] for p in client.get("/api/performances").json() if p["performer_name"] == name)

    assert client.post(f"/api/set-active/{entry}").status_code == 200
    cue = _latest("console_cue", entry)
    assert cue and cue[0]["source"] == "admin:console" and name in cue[0]["summary"]

    assert client.patch(f"/api/status/{entry}", json={"status": "Done"}).status_code == 200
    st = _latest("console_status", entry)
    assert st and "→ Done" in st[0]["summary"]

    client.post(f"/api/set-active/{entry}")
    assert client.post("/api/clear-active").status_code == 200
    assert _latest("console_uncue", entry)

    assert client.patch(f"/api/performance-notes/{entry}", json={"notes": "Use mic 2"}).status_code == 200
    assert "→ Use mic 2" in _latest("console_notes", entry)[0]["summary"]

    assert client.post("/api/reorder-queue", json={"items": [{"entry_id": entry, "sequence_order": 1}],
                                                   "should_save_files": False}).status_code == 200
    assert _latest("console_reorder")

    assert client.post("/api/export-now").status_code == 200
    assert _latest("export_run")
    assert client.get("/api/admin/data/download?format=csv").status_code in (200, 400)


def test_activity_api_adds_local_time_and_event_create_logged(client):
    activity_log.log_change("backup_run", "Manual backup")
    rows = client.get("/api/admin/activity-logs?days=1").json()
    assert rows and all(r.get("time_local") for r in rows)
    assert any(r["summary"] == "Ran backup: Manual backup" for r in rows)
