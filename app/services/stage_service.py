import os
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from app.config import settings, get_setting, parse_event_datetime
from app.services.db_service import db_service
from app.services.media_asset_service import media_asset_service

logger = logging.getLogger("stage-service")


class StageService:
    @staticmethod
    def get_gallery_images() -> List[str]:
        """Returns gallery URLs in the order saved by the admin."""
        return [item["url"] for item in media_asset_service.gallery_items()]

    @staticmethod
    def is_eligible_for_stage(p) -> bool:
        """Determines if a performance is ready to be cued backstage or onstage."""
        ptype = (getattr(p, "performance_type", None) or "").strip().lower()
        if "no-track" in ptype or "notrack" in ptype or "no track" in ptype:
            return True
        if "acoustic" in ptype or "live" in ptype:
            return True
        if "group" in ptype and "karaoke" not in ptype:
            return True
        # Backing track present in the event folder
        track_status = getattr(p, "track_status", None)
        track_version = getattr(p, "track_version", None)
        if track_status == "Uploaded" or bool(track_version):
            return True
        return False

    def get_live_status(self) -> Dict[str, Any]:
        """Calculates stage breakdown (now performing, up next, upcoming, done, hold) for /live."""
        from app.services.event_service import event_service

        last_sync = db_service.get_last_sync_time()
        queue = event_service.get_stage_queue()
        now_performing = None
        up_next = []
        upcoming = []
        performed = []
        on_hold = []

        active_id = db_service.get_active_entry_id()
        if active_id:
            now_performing = next((p for p in queue if p.entry_id == active_id), None)

        now_id = now_performing.entry_id if now_performing else None

        pending = []
        for p in queue:
            if p.entry_id == now_id:
                continue
            if p.performance_status in ("Performed", "Done"):
                performed.append(p)
            elif p.performance_status in ("On Hold", "Skipped"):
                on_hold.append(p)
            else:
                pending.append(p)

        # The audience sees the running order: backing-track readiness is an operator concern.
        # With an act on stage, the acts after it come next, then any earlier acts not yet performed (same as /schedule).
        if now_performing is not None:
            now_pos = queue.index(now_performing)
            pending = [p for p in pending if queue.index(p) > now_pos] + [p for p in pending if queue.index(p) < now_pos]
        up_next = pending[:2]
        upcoming = pending[2:]

        # `queue` is already in running order (sequence_order), so up_next and upcoming follow it as is.

        event_start_time = get_setting("event_start_time") or get_setting("event_date_time") or settings.event.start_time
        if not isinstance(event_start_time, str):
            event_start_time = ""
        event_start_time_iso = parse_event_datetime(event_start_time, tz_name=settings.event.timezone)

        return {
            "event_name": settings.event.name,
            "event_subtitle": settings.event.subtitle,
            "event_start_time": event_start_time,
            "event_start_time_iso": event_start_time_iso,
            "doors_open_time": get_setting("doors_open_time", settings.event.doors_open_time or "") or "",
            "post_event_link_url": get_setting("post_event_link_url", settings.event.post_event_link_url or "") or "",
            "now_performing": now_performing,
            "up_next": up_next,
            "upcoming": upcoming,
            "performed": performed,
            "on_hold": on_hold,
            "total_count": len(queue),
            "completed_count": len(performed),
            "last_synced_at": last_sync,
            "is_dirty": db_service.is_sequence_dirty(),
            "active_entry_id": active_id,
            "gallery_images": self.get_gallery_images(),
            "announcement": str(get_setting("announcement", "") or ""),
        }


stage_service = StageService()
