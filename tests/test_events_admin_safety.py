"""Two-admin safety, copied-event cleanliness, one date field and Delete event (review items 14, 16, 22)."""
import os
import glob
import sqlite3
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings

ADMIN = {"X-Admin-PIN": settings.admin_pin}


@pytest.fixture
def admin():
    c = TestClient(app)
    c.headers.update(ADMIN)
    return c


@pytest.fixture
def client():
    return TestClient(app)


def _delete(admin, event_id, confirm):
    return admin.request("DELETE", f"/api/admin/events/{event_id}", json={"confirm": confirm})


# ---------------------------------------------------------------- 14(a) stale saves
def test_settings_save_with_stale_version_is_refused(admin):
    v0 = admin.get("/api/admin/settings").json()["settings_version"]
    a = admin.put("/api/admin/settings", json={"settings": {"event_subtitle": "A"}, "expected_settings_version": v0})
    assert a.status_code == 200
    v1 = a.json()["settings_version"]
    assert v1 != v0
    b = admin.put("/api/admin/settings", json={"settings": {"event_subtitle": "B"}, "expected_settings_version": v0})
    assert b.status_code == 409 and "Someone else saved" in b.json()["detail"]
    assert admin.get("/api/admin/settings").json()["event_subtitle"] == "A"
    ok = admin.put("/api/admin/settings", json={"settings": {"event_subtitle": "B"}, "expected_settings_version": v1})
    assert ok.status_code == 200


def test_settings_save_without_a_version_still_works_and_bumps_it(admin):
    v0 = admin.get("/api/admin/settings").json()["settings_version"]
    assert admin.put("/api/admin/settings", json={"settings": {"event_subtitle": "X"}}).status_code == 200
    assert admin.get("/api/admin/settings").json()["settings_version"] != v0


def test_wizard_autosave_does_not_change_the_version(admin):
    v0 = admin.get("/api/admin/settings").json()["settings_version"]
    r = admin.put("/api/admin/settings", json={"settings": {"wizard_step": 2}, "expected_event_id": settings.event.id})
    assert r.status_code == 200
    assert admin.get("/api/admin/settings").json()["settings_version"] == v0


def test_preset_apply_with_stale_version_is_refused(admin):
    v0 = admin.get("/api/admin/settings").json()["settings_version"]
    admin.put("/api/admin/settings", json={"settings": {"event_subtitle": "Changed"}})
    r = admin.post("/api/admin/apply-preset", json={"preset": "musical_night", "expected_settings_version": v0})
    assert r.status_code == 409


def test_participant_edit_with_stale_stamp_is_refused(admin, client):
    res = client.post("/api/signup", json={"performer_name": "Aarav Menon", "contact_info": "6105550100", "age_group": "Senior",
                                           "performances": [{"performance_type": "Solo", "song_title": "Song"}]})
    eid = res.json()["entry_ids"][0]
    row = next(p for p in admin.get("/api/admin/participants").json() if p["entry_id"] == eid)
    stamp = row["last_updated"]
    first = admin.put(f"/api/admin/participants/{eid}", params={"expected_last_updated": stamp}, json={"song_title": "First"})
    assert first.status_code == 200
    second = admin.put(f"/api/admin/participants/{eid}", params={"expected_last_updated": stamp}, json={"song_title": "Second"})
    assert second.status_code == 409 and "Someone else saved" in second.json()["detail"]
    row = next(p for p in admin.get("/api/admin/participants").json() if p["entry_id"] == eid)
    assert row["song_title"] == "First"
    assert admin.put(f"/api/admin/participants/{eid}", params={"expected_last_updated": row["last_updated"]},
                     json={"song_title": "Third"}).status_code == 200


# ---------------------------------------------------------------- 14(d) duplicate names
def test_duplicate_event_name_refused_case_insensitively(admin):
    assert admin.post("/api/admin/events", json={"name": "Spring Show", "activate": False}).status_code == 200
    r = admin.post("/api/admin/events", json={"name": "  spring   SHOW ", "activate": False})
    assert r.status_code == 400 and "already" in r.json()["detail"]


def test_rename_to_another_events_name_refused(admin):
    admin.put("/api/admin/settings", json={"settings": {"event_name": "Alpha Night"}})
    admin.post("/api/admin/events", json={"name": "Beta Night", "activate": True})
    r = admin.put("/api/admin/settings", json={"settings": {"event_name": "alpha night"}})
    assert r.status_code == 400 and "already" in r.json()["detail"]
    # keeping the current name (the form always sends it) is fine
    assert admin.put("/api/admin/settings", json={"settings": {"event_name": "Beta Night"}}).status_code == 200


# ---------------------------------------------------------------- 16 copied events
def test_copied_event_shows_old_notes_in_admin_and_never_leaks_other_defaults(admin, client, monkeypatch):
    monkeypatch.setattr(settings.event, "general_notes", "ENV NOTES")
    monkeypatch.setattr(settings.event, "external_link_url", "https://old.example/fee")
    admin.put("/api/admin/settings", json={"settings": {"general_notes": "Doors at 5. Call 610-555-0100.",
                                                        "external_link_url": "https://zeffy.example/old",
                                                        "event_time_range": "5:00 PM - 9:00 PM EST"}})
    r = admin.post("/api/admin/events", json={"name": "Next Show", "start_time": "12-06-2027 11:25AM", "copy_from": "current"})
    assert r.status_code == 200
    assert admin.get("/api/admin/settings").json()["general_notes"] == "Doors at 5. Call 610-555-0100."
    info = client.get("/api/event-info").json()
    assert info["general_notes"] == "Doors at 5. Call 610-555-0100."   # what admin sees is what is published
    assert info["external_link_url"] == ""                              # old fee link not carried or leaked
    assert info["time_range"] == ""                                     # no 5-9 PM fallback


def test_blank_event_has_no_notes_time_or_link_fallback(admin, client, monkeypatch):
    monkeypatch.setattr(settings.event, "general_notes", "ENV NOTES")
    monkeypatch.setattr(settings.event, "time_range", "5:00 PM - 9:00 PM EDT")
    monkeypatch.setattr(settings.event, "external_link_url", "https://old.example/fee")
    admin.post("/api/admin/events", json={"name": "Blank Show", "copy_from": "none"})
    info = client.get("/api/event-info").json()
    assert info["general_notes"] == "" and info["time_range"] == "" and info["external_link_url"] == ""
    assert info["event_start_time"] == ""


# ---------------------------------------------------------------- 16 one date field
def test_saving_either_date_field_keeps_both_equal(admin, client):
    admin.put("/api/admin/settings", json={"settings": {"event_start_time": "12-06-2027 05:00PM"}})
    s = admin.get("/api/admin/settings").json()
    assert s["event_start_time"] == s["event_date_time"] == "12-06-2027 05:00PM"
    admin.put("/api/admin/settings", json={"settings": {"event_date_time": "01-02-2028 07:00PM"}})
    s = admin.get("/api/admin/settings").json()
    assert s["event_start_time"] == s["event_date_time"] == "01-02-2028 07:00PM"
    assert client.get("/api/event-info").json()["event_start_time"] == "01-02-2028 07:00PM"


def test_legacy_date_only_database_is_migrated_on_bootstrap(admin):
    from app.services.db_service import db_service
    from app.services.event_manager import event_manager
    db_service.set_app_setting("event_start_time", "")
    db_service.set_app_setting("event_date_time", "03-04-2028 06:00PM")
    event_manager.reconcile_event_date()
    s = admin.get("/api/admin/settings").json()
    assert s["event_start_time"] == "03-04-2028 06:00PM" == s["event_date_time"]
    db_service.set_app_setting("event_date_time", "stale")
    event_manager.reconcile_event_date()
    assert admin.get("/api/admin/settings").json()["event_date_time"] == "03-04-2028 06:00PM"


# ---------------------------------------------------------------- 22 delete event
def test_delete_requires_the_pin(client):
    assert client.request("DELETE", "/api/admin/events/x", json={"confirm": "x"}).status_code == 401


def test_delete_refuses_the_active_event(admin):
    r = _delete(admin, "test-event", "anything")
    assert r.status_code == 400 and "active" in r.json()["detail"].lower()
    assert os.path.isdir(os.path.join(settings.storage.events_dir, "test-event"))


def test_delete_needs_the_typed_name_and_backs_up_first(admin, client):
    admin.post("/api/admin/events", json={"name": "Doomed Show", "activate": False})
    folder = os.path.join(settings.storage.events_dir, "doomed-show")
    assert os.path.isdir(folder)
    assert _delete(admin, "doomed-show", "doomed-show").status_code == 400      # the id is not the name
    assert _delete(admin, "doomed-show", "").status_code == 400
    assert os.path.isdir(folder)
    r = _delete(admin, "doomed-show", "Doomed Show")
    assert r.status_code == 200, r.text
    assert not os.path.exists(folder)
    backups = glob.glob(os.path.join(settings.storage.events_dir, ".deleted", "doomed-show-*.db"))
    assert len(backups) == 1 and r.json()["backup"] == os.path.basename(backups[0])
    conn = sqlite3.connect(backups[0])
    try:
        assert conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0] > 0
    finally:
        conn.close()
    ids = [e["id"] for e in admin.get("/api/admin/events").json()["events"]]
    assert "doomed-show" not in ids and ".deleted" not in ids


def test_delete_unknown_event_is_a_clean_400(admin):
    assert _delete(admin, "nope", "nope").status_code == 400
