from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.services.db_service import db_service
from app.services.event_service import event_service

ADMIN = {"X-Admin-PIN": settings.admin_pin}


def _acts(n, with_track=()):
    """Create n solo acts in running order 1..n; indexes in with_track get a backing track."""
    ids = []
    for i in range(n):
        eid = db_service.create_performance(performer_name=f"Singer {i + 1}", song_title=f"Song {i + 1}",
                                            performance_type="Solo", contact_info="6105550100")
        if i in with_track:
            event_service.update_track_metadata(eid, "", status="Uploaded")
        ids.append(eid)
    event_service.update_sequence_orders([{"entry_id": e, "sequence_order": i + 1} for i, e in enumerate(ids)], push=False)
    return ids


def _status(client, ids):
    return {p["entry_id"]: p["performance_status"] for p in client.get("/api/performances").json() if p["entry_id"] in ids}


def test_cueing_a_second_act_clears_the_first_from_the_stage():
    ids = _acts(3)
    with TestClient(app) as client:
        assert client.post(f"/api/set-active/{ids[0]}", headers=ADMIN).status_code == 200
        assert client.post(f"/api/set-active/{ids[2]}", headers=ADMIN).status_code == 200
        states = _status(client, ids)
        assert [e for e, s in states.items() if s == "On Stage"] == [ids[2]]
        assert states[ids[0]] == "Upcoming"
        live = client.get("/api/live-status").json()
        assert live["now_performing"]["entry_id"] == ids[2]
        assert ids[0] in [p["entry_id"] for p in live["up_next"]]


def test_cueing_clears_a_stale_on_stage_act_that_is_not_the_active_cue():
    ids = _acts(3)
    event_service.update_status(ids[1], "On Stage")     # leftover from an older bug
    event_service.set_active_performance(ids[0])
    states = {p.entry_id: p.performance_status for p in event_service.get_performances()}
    assert states[ids[0]] == "On Stage" and states[ids[1]] == "Upcoming"


def test_up_next_follows_the_running_order_even_without_a_backing_track():
    ids = _acts(6, with_track=(0, 5))     # acts 2-5 have no track
    with TestClient(app) as client:
        live = client.get("/api/live-status").json()
        assert [p["entry_id"] for p in live["up_next"]] == ids[:2]
        assert [p["entry_id"] for p in live["upcoming"]] == ids[2:]
        client.post(f"/api/set-active/{ids[0]}", headers=ADMIN)
        live = client.get("/api/live-status").json()
        assert [p["entry_id"] for p in live["up_next"]] == ids[1:3]      # next acts, track or not
        assert [p["entry_id"] for p in live["upcoming"]] == ids[3:]


def test_lists_stay_in_sequence_order_after_a_reorder():
    ids = _acts(5, with_track=(4,))
    event_service.update_sequence_orders([{"entry_id": ids[4], "sequence_order": 1}] +
                                         [{"entry_id": e, "sequence_order": i + 2} for i, e in enumerate(ids[:4])], push=False)
    with TestClient(app) as client:
        live = client.get("/api/live-status").json()
    order = [p["entry_id"] for p in live["up_next"] + live["upcoming"]]
    assert order == [ids[4]] + ids[:4]
    seqs = [p["sequence_order"] for p in live["up_next"] + live["upcoming"]]
    assert seqs == sorted(seqs)


def test_marking_on_stage_by_status_also_clears_the_previous_act():
    ids = _acts(2)
    with TestClient(app) as client:
        assert client.post(f"/api/set-active/{ids[0]}", headers=ADMIN).status_code == 200
        res = client.patch(f"/api/status/{ids[1]}", json={"status": "On Stage"}, headers=ADMIN)
        assert res.status_code == 200
        states = _status(client, ids)
        assert [e for e, s in states.items() if s == "On Stage"] == [ids[1]]
        assert states[ids[0]] == "Upcoming"


def test_up_next_starts_after_the_act_on_stage_then_earlier_unperformed_acts():
    ids = _acts(5)
    with TestClient(app) as client:
        assert client.post(f"/api/set-active/{ids[2]}", headers=ADMIN).status_code == 200
        live = client.get("/api/live-status").json()
        assert [p["entry_id"] for p in live["up_next"]] == [ids[3], ids[4]]
        assert [p["entry_id"] for p in live["upcoming"] if p["entry_id"] in ids] == [ids[0], ids[1]]
