"""Automatic event phase (Upcoming -> Live -> Finished) and what guests may do in each."""
import io
import uuid
import zoneinfo
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app import event_phase
from app.config import settings
from app.main import app
from app.services.db_service import db_service

TZ = zoneinfo.ZoneInfo("America/New_York")


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin_client():
    c = TestClient(app)
    c.headers.update({"X-Admin-PIN": settings.admin_pin})
    return c


def set_window(monkeypatch, start_offset_h, end_offset_h):
    """Put the event window relative to now (hours; negative is the past)."""
    now = datetime.now(TZ).replace(second=0, microsecond=0)
    start, end = now + timedelta(hours=start_offset_h), now + timedelta(hours=end_offset_h)
    monkeypatch.setattr(settings.event, "timezone", "America/New_York")
    monkeypatch.setattr(settings.event, "start_time", start.strftime("%Y-%m-%dT%H:%M"))
    monkeypatch.setattr(settings.event, "time_range", f"{start:%I:%M %p} - {end:%I:%M %p} EDT")


def upcoming(monkeypatch): set_window(monkeypatch, 24, 28)
def live(monkeypatch): set_window(monkeypatch, -1, 3)
def finished(monkeypatch): set_window(monkeypatch, -6, -2)


def signup_body(name=None):
    return {"performer_name": name or f"Phase Singer {uuid.uuid4().hex[:6]}", "contact_info": "555-111-2222",
            "age_group": "Senior", "performances": [{"performance_type": "Solo", "song_title": "Phase Song"}]}


# ------------------------------------------------------------------ computing the phase
def test_phase_follows_the_clock(monkeypatch):
    upcoming(monkeypatch)
    assert event_phase.current_phase() == "upcoming"
    live(monkeypatch)
    assert event_phase.current_phase() == "live"
    finished(monkeypatch)
    assert event_phase.current_phase() == "finished"


def test_end_time_comes_from_the_time_range_and_defaults_to_five_hours(monkeypatch):
    monkeypatch.setattr(settings.event, "start_time", "2026-12-06T17:00")
    monkeypatch.setattr(settings.event, "time_range", "5:00 PM - 9:30 PM EST")
    start, end = event_phase.event_window()
    assert (end - start) == timedelta(hours=4, minutes=30)
    monkeypatch.setattr(settings.event, "time_range", "Evening")
    start, end = event_phase.event_window()
    assert (end - start) == timedelta(hours=5)
    monkeypatch.setattr(settings.event, "time_range", "7:00 PM - 1:00 AM")  # ends after midnight
    start, end = event_phase.event_window()
    assert (end - start) == timedelta(hours=8)


def test_unreadable_start_time_stays_upcoming(monkeypatch):
    monkeypatch.setattr(settings.event, "start_time", "sometime in the winter")
    assert event_phase.current_phase() == "upcoming"
    monkeypatch.setattr(settings.event, "start_time", "")
    assert event_phase.current_phase() == "upcoming"


def test_event_info_exposes_phase_and_end(client, monkeypatch):
    for setter, expected in ((upcoming, "upcoming"), (live, "live"), (finished, "finished")):
        setter(monkeypatch)
        info = client.get("/api/event-info").json()
        assert info["event_phase"] == expected
        assert info["event_end_time_iso"]


# ------------------------------------------------------------------ guest permissions = switch AND phase
def test_flags_close_with_the_phase(client, monkeypatch):
    settings.event.payment_url = "https://pay.example/fee"
    monkeypatch.setattr(settings.event, "payment_url", "https://pay.example/fee")
    upcoming(monkeypatch)
    info = client.get("/api/event-info").json()
    assert all(info[k] for k in ("signup_enabled", "food_signup_enabled", "food_signup_open", "track_upload_enabled", "performer_edits_enabled"))
    assert info["payment_url"] == "https://pay.example/fee"
    live(monkeypatch)
    info = client.get("/api/event-info").json()
    assert not any(info[k] for k in ("signup_enabled", "food_signup_open", "track_upload_enabled"))
    assert info["food_signup_enabled"] is True          # the food board itself stays on view
    assert info["performer_edits_enabled"] is True      # performers may still fix a title during the show
    assert info["payment_url"] == "" and info["payment_enabled"] is False
    finished(monkeypatch)
    assert client.get("/api/event-info").json()["performer_edits_enabled"] is False
    config = client.get("/api/signup/config").json()
    assert config["event_phase"] == "finished" and config["signup_enabled"] is False and config["payment_url"] == ""


def test_admin_switch_still_closes_things_early(client, admin_client, monkeypatch):
    upcoming(monkeypatch)
    assert admin_client.put("/api/admin/settings", json={"signup_enabled": False}).status_code == 200
    assert client.get("/api/event-info").json()["signup_enabled"] is False
    res = client.post("/api/signup", json=signup_body())
    assert res.status_code == 400


def test_signup_is_refused_server_side_after_the_start(client, monkeypatch):
    upcoming(monkeypatch)
    assert client.post("/api/signup", json=signup_body()).status_code == 200
    for setter in (live, finished):
        setter(monkeypatch)
        res = client.post("/api/signup", json=signup_body())
        assert res.status_code == 400
        assert "closed" in res.json()["detail"].lower()


def test_dish_routes_close_for_guests_but_not_for_admins(client, admin_client, monkeypatch):
    upcoming(monkeypatch)
    uid = uuid.uuid4().hex[:6]
    item_id = db_service.add_food_item(f"Phase Dish {uid}", db_service.add_food_group(f"Phase Group {uid}"))
    claim = {"signer_name": f"Phase Cook {uid}", "signer_phone": "6105551234", "item_id": item_id, "dish_description": "x"}
    res = client.post("/api/signup/food", json=claim)
    assert res.status_code == 200
    signup_id = res.json()["signup_id"]
    live(monkeypatch)
    item2 = db_service.add_food_item(f"Phase Dish B {uid}", db_service.add_food_group(f"Phase Group B {uid}"))
    assert client.post("/api/signup/food", json={**claim, "item_id": item2, "signer_name": f"Late {uid}"}).status_code == 400
    proof = {"signer_name": claim["signer_name"], "signer_phone": claim["signer_phone"]}
    assert client.request("DELETE", f"/api/signup/food/{signup_id}", json=proof).status_code == 400
    assert admin_client.request("DELETE", f"/api/signup/food/{signup_id}").status_code == 200


def test_track_upload_is_refused_server_side_after_the_start(client, monkeypatch):
    upcoming(monkeypatch)
    entry_id = client.post("/api/signup", json=signup_body()).json()["entry_ids"][0]
    for setter in (live, finished):
        setter(monkeypatch)
        res = client.post("/api/upload", data={"entry_id": entry_id, "submission_type": "file"},
                          files={"file": ("t.mp3", io.BytesIO(b"ID3" + b"\0" * 100), "audio/mpeg")})
        assert res.status_code != 200
        assert "disabled" in res.text.lower() or "closed" in res.text.lower()


def test_performer_edits_stay_open_while_live_and_close_when_finished(client, monkeypatch):
    upcoming(monkeypatch)
    name = f"Phase Editor {uuid.uuid4().hex[:6]}"
    entry_id = client.post("/api/signup", json=signup_body(name)).json()["entry_ids"][0]
    live(monkeypatch)
    assert client.put(f"/api/signup/performance/{entry_id}", json={"song_title": "Live Edit"}).status_code == 200
    assert client.get(f"/api/performer/profile?name={name}").json()["edits_enabled"] is True
    finished(monkeypatch)
    assert client.put(f"/api/signup/performance/{entry_id}", json={"song_title": "Late Edit"}).status_code == 400
    assert client.put("/api/performer/rename", json={"old_name": name, "new_name": name + " B"}).status_code == 400
    assert client.post("/api/performer/performances", json={
        "performer_name": name, "performance_type": "Solo", "song_title": "Another"}).status_code == 400
    profile = client.get(f"/api/performer/profile?name={name}").json()
    assert profile["edits_enabled"] is False and profile["track_upload_enabled"] is False


def test_profile_keeps_a_dish_visible_but_read_only_when_dishes_close(client, monkeypatch):
    upcoming(monkeypatch)
    live(monkeypatch)
    # No dish, switch on: the page still shows (food_enabled) but guests cannot add one (food_open)
    profile = client.get(f"/api/performer/profile?name=Nobody {uuid.uuid4().hex[:4]}").json()
    assert profile["food_enabled"] is True and profile["food_open"] is False


# ------------------------------------------------------------------ pages
def test_navigation_stops_pushing_sign_up(client, monkeypatch):
    upcoming(monkeypatch)
    assert "gn-link-signup" in client.get("/schedule").text
    live(monkeypatch)
    page = client.get("/schedule").text
    assert "gn-link-signup" not in page and "gn-link-my-entry" in page
    finished(monkeypatch)
    page = client.get("/schedule").text
    assert "gn-link-signup" not in page and "gn-link-my-entry" not in page


def test_live_status_reports_phase_and_hides_the_signup_qr(client, monkeypatch):
    upcoming(monkeypatch)
    data = client.get("/api/live-status").json()
    assert data["event_phase"] == "upcoming" and data["signups_open"] is True
    finished(monkeypatch)
    data = client.get("/api/live-status").json()
    assert data["event_phase"] == "finished" and data["signups_open"] is False


def test_my_entry_page_has_the_edits_closed_banner():
    html = open("app/static/index.html", encoding="utf-8").read()
    assert 'id="edits-closed-notice"' in html and "Edits are closed" in html
    js = open("app/static/js/intake/init.js", encoding="utf-8").read()
    assert "performer_edits_enabled === false" in js
