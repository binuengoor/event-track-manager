"""Phone-sized, read-only run sheet for organisers. The page shell is public (like /admin and /console, which
sign in with the PIN in the page); the data endpoint is admin-only."""
import os
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse

from app.routers.auth import verify_admin_pin
from app.services.db_service import db_service

router = APIRouter(tags=["run-sheet"])

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def track_state(perf: dict) -> str:
    """Same rule as the admin Lineup badge: ready, acoustic (no track needed) or needs track."""
    status = str(perf.get("track_status") or "").lower()
    if status == "acoustic":
        return "No track needed"
    if status in ("uploaded", "ready") or (perf.get("track_file") and status != "pending"):
        return "Ready"
    return "Needs track"


def build_run_sheet(perfs: list, active_entry_id) -> dict:
    ordered = sorted(perfs, key=lambda p: p.get("sequence_order") if p.get("sequence_order") is not None else 9999)
    acts = []
    for p in ordered:
        who = (p.get("performer_name") or "").strip()
        if (p.get("partner_name") or "").strip():
            who += f" & {p['partner_name'].strip()}"
        acts.append({
            "number": p.get("sequence_order"),
            "entry_id": p.get("entry_id"),
            "performer": who,
            "song": p.get("song_title") or "",
            "track": track_state(p),
            "status": p.get("performance_status") or "",
            "current": p.get("performance_status") == "On Stage" or (bool(active_entry_id) and p.get("entry_id") == active_entry_id),
        })
    return {"acts": acts, "generated_at": datetime.now(timezone.utc).isoformat()}


@router.get("/api/admin/run-sheet")
def get_run_sheet(_authorized: bool = Depends(verify_admin_pin)):
    return build_run_sheet(db_service.get_all_performances(), db_service.get_active_entry_id())


@router.get("/run-sheet", response_class=HTMLResponse)
async def serve_run_sheet_page():
    path = os.path.join(APP_DIR, "templates", "run-sheet.html")
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Run sheet page not found")
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    version = int(datetime.now(timezone.utc).timestamp())
    html = html.replace("/static/js/run-sheet.js", f"/static/js/run-sheet.js?v={version}")
    response = HTMLResponse(content=html)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response
