import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.schemas import check_http_url, check_event_datetime, check_running_order
from app.services.db_service import db_service

ADMIN = {"X-Admin-PIN": settings.admin_pin}


def _act(name="Val Singer", title="Val Song"):
    return db_service.create_performance(performer_name=name, song_title=title,
                                         performance_type="Solo", contact_info="6105550100")


def test_url_check_accepts_http_and_blank_and_rejects_scripts():
    assert check_http_url("", "Link") == ""
    assert check_http_url(" https://example.com/pay ", "Link") == "https://example.com/pay"
    assert check_http_url("/media/poster.png", "Poster", allow_relative=True) == "/media/poster.png"
    for bad in ("javascript:alert(1)", "data:text/html,x", "ftp://x.com", "//evil.com", "not a url", "/rel"):
        with pytest.raises(ValueError):
            check_http_url(bad, "Link")


def test_datetime_check():
    assert check_event_datetime("09-19-2026 05:00PM", "t") == "09-19-2026 05:00PM"
    assert check_event_datetime("2026-09-19T17:00:00-04:00", "t")
    assert check_event_datetime("", "t") == ""
    with pytest.raises(ValueError):
        check_event_datetime("garbage", "t")


def test_running_order_check():
    check_running_order([{"entry_id": "a", "sequence_order": 1}, {"entry_id": "b", "sequence_order": 2}])
    for bad in ([{"entry_id": "a", "sequence_order": 0}],
                [{"entry_id": "a", "sequence_order": 1}, {"entry_id": "b", "sequence_order": 1}],
                [{"entry_id": "a", "sequence_order": 1}, {"entry_id": "a", "sequence_order": 2}]):
        with pytest.raises(ValueError):
            check_running_order(bad)


def test_admin_edit_rejects_blank_name_bad_status_and_zero_order():
    eid = _act()
    with TestClient(app) as c:
        for body in ({"performer_name": "   "}, {"performance_status": "Banana"}, {"sequence_order": 0},
                     {"song_title": "x" * 151}):
            r = c.put(f"/api/admin/participants/{eid}", json=body, headers=ADMIN)
            assert r.status_code == 400, body
            assert isinstance(r.json()["detail"], str)
        ok = c.put(f"/api/admin/participants/{eid}", json={"performance_status": "Skipped", "song_title": ""}, headers=ADMIN)
        assert ok.status_code == 200


@pytest.mark.parametrize("key", ["payment_url", "external_link_url", "post_event_link_url", "event_poster_url"])
def test_settings_reject_javascript_urls(key):
    with TestClient(app) as c:
        r = c.put("/api/admin/settings", json={"settings": {key: "javascript:alert(1)"}}, headers=ADMIN)
        assert r.status_code == 400
        assert c.put("/api/admin/settings", json={"settings": {key: "https://example.com/x"}}, headers=ADMIN).status_code == 200
        assert c.put("/api/admin/settings", json={"settings": {key: ""}}, headers=ADMIN).status_code == 200


def test_settings_reject_unparseable_start_time():
    with TestClient(app) as c:
        assert c.put("/api/admin/settings", json={"settings": {"event_start_time": "garbage"}}, headers=ADMIN).status_code == 400
        assert c.put("/api/admin/settings", json={"settings": {"event_date_time": "garbage"}}, headers=ADMIN).status_code == 400
        assert c.put("/api/admin/settings", json={"settings": {"event_start_time": "09-19-2026 05:00PM"}}, headers=ADMIN).status_code == 200


def test_reorder_rejects_duplicates_zero_and_unknown_ids():
    a, b = _act("Re One"), _act("Re Two")
    with TestClient(app) as c:
        def post(items):
            return c.post("/api/reorder-queue", json={"items": items}, headers=ADMIN)
        assert post([{"entry_id": a, "sequence_order": 1}, {"entry_id": b, "sequence_order": 1}]).status_code == 400
        assert post([{"entry_id": a, "sequence_order": 0}]).status_code == 400
        assert post([{"entry_id": "NOPE-1", "sequence_order": 5}]).status_code == 400
        assert post([{"entry_id": a, "sequence_order": 1}, {"entry_id": b, "sequence_order": 2}]).status_code == 200


def test_signup_allows_empty_song_but_limits_length_and_blank_name():
    with TestClient(app) as c:
        def signup(name, title):
            return c.post("/api/signup", json={"performer_name": name, "contact_info": "6105550133",
                                               "age_group": "Senior", "performances": [{"performance_type": "Solo", "song_title": title}]})
        assert signup("   ", "Song").status_code == 400
        too_long = signup("Long Title Person", "s" * 151)
        assert too_long.status_code == 400 and "150" in too_long.json()["detail"]
        assert signup("N" * 151, "Song").status_code == 400
        r = signup("Empty Title Person", "")
        assert r.status_code == 200, r.text


def test_youtube_link_must_be_http():
    eid = _act("Yt Singer")
    with TestClient(app) as c:
        r = c.post("/api/upload", data={"entry_id": eid, "submission_type": "youtube", "youtube_url": "javascript:alert(1)"}, headers=ADMIN)
        assert r.status_code == 400 and "HTTP" in r.json()["detail"]
