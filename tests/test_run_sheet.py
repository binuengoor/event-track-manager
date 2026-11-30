from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.services.db_service import db_service
from app.services.event_service import event_service

ADMIN = {"X-Admin-PIN": settings.admin_pin}


def _acts():
    ids = []
    for i in range(3):
        ids.append(db_service.create_performance(performer_name=f"Runner {i + 1}", song_title=f"Tune {i + 1}",
                                                 performance_type="Solo", contact_info="6105559999"))
    event_service.update_track_metadata(ids[0], "", status="Uploaded")
    event_service.update_sequence_orders([{"entry_id": e, "sequence_order": n + 1} for n, e in enumerate(ids)], push=False)
    return ids


def test_run_sheet_needs_admin_and_has_no_contact_details():
    with TestClient(app) as client:
        ids = _acts()
        assert client.get("/api/admin/run-sheet").status_code == 401
        res = client.get("/api/admin/run-sheet", headers=ADMIN)
        assert res.status_code == 200
        assert "6105559999" not in res.text
        acts = [a for a in res.json()["acts"] if a["entry_id"] in ids]
        assert [a["performer"] for a in acts] == ["Runner 1", "Runner 2", "Runner 3"]
        assert [a["track"] for a in acts] == ["Ready", "Needs track", "Needs track"]
        assert [a["number"] for a in acts] == sorted(a["number"] for a in acts)


def test_run_sheet_marks_current_act():
    with TestClient(app) as client:
        ids = _acts()
        assert client.post(f"/api/set-active/{ids[1]}", headers=ADMIN).status_code == 200
        acts = {a["entry_id"]: a for a in client.get("/api/admin/run-sheet", headers=ADMIN).json()["acts"]}
        assert acts[ids[1]]["current"] is True
        assert acts[ids[0]]["current"] is False


def test_run_sheet_page_serves_and_is_linked_from_console():
    with TestClient(app) as client:
        page = client.get("/run-sheet")
        assert page.status_code == 200
        assert "Running order" in page.text
        assert "/static/js/run-sheet.js" in page.text
        assert "/run-sheet" in client.get("/console").text
