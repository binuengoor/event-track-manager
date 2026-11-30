import json
import logging
from fastapi import APIRouter

from app.features import guest_enabled, public_flags
from app.event_phase import current_phase, event_start_text, event_time_range_text, event_window
from app.config import settings, get_setting, parse_event_datetime
from app.services.downloader_client import downloader_client
from app.services.audio_workflow_service import audio_workflow_service
from app.services import hero_video

logger = logging.getLogger("event-router")

router = APIRouter(tags=["event"])


def _event_value(*keys, fallback=""):
    """This event's own value for a public field. The first key stored in the event database wins (even when
    blank), so a copied or new event never falls back to the deployment defaults, which describe another event.
    Only an event database with none of the keys stored at all uses ``fallback``."""
    from app.services.db_service import db_service
    for key in keys:
        raw = db_service.get_app_setting(key)
        if raw is None:
            continue
        try:
            value = json.loads(raw) if raw not in ("",) else ""
        except Exception:
            value = raw
        return value if isinstance(value, str) else ("" if value is None else str(value))
    return fallback or ""


@router.get("/api/event-info")
def get_event_info():
    external_link_url = _event_value("external_link_url", fallback=settings.event.external_link_url)
    payment_url = _event_value("payment_url", fallback=settings.event.payment_url)
    poster_url = get_setting("event_poster_url")
    if poster_url is None:
        poster_url = settings.event.poster_url
    header_brand_title = get_setting("header_brand_title") or getattr(settings.event, "header_brand_title", "") or "Event"
    header_brand_subtitle = get_setting("header_brand_subtitle") or getattr(settings.event, "header_brand_subtitle", "Musical Night")
    event_name = get_setting("event_name") or settings.event.name
    event_subtitle = get_setting("event_subtitle") or settings.event.subtitle
    # event_start_time is the one date field; event_date_time is only read for databases that predate it
    start_time = _event_value("event_start_time", "event_date_time", fallback=settings.event.start_time)
    if not start_time:
        start_time = _event_value("event_date_time")
    venue = _event_value("event_venue", "venue", fallback=settings.event.venue)
    time_range = _event_value("event_time_range", "time_range", fallback=settings.event.time_range)
    general_notes = _event_value("general_notes", fallback=settings.event.general_notes)

    hero_tag_primary = get_setting("hero_tag_primary") or getattr(settings.event, "hero_tag_primary", "Musical Evening")
    hero_tag_status = get_setting("hero_tag_status") or getattr(settings.event, "hero_tag_status", "Stage Ready")

    payment_enabled = guest_enabled("payment_enabled")
    window = event_window()
    effective_payment_url = payment_url if payment_enabled else ""

    return {
        "event_id": get_setting("event_id") or settings.event.id,
        "theme_accent": get_setting("theme_accent", "coral"),
        "header_brand_title": header_brand_title,
        "header_brand_subtitle": header_brand_subtitle,
        "event_name": event_name,
        "app_title": event_name,
        "app_subtitle": event_subtitle,
        "event_start_time": start_time,
        "event_start_time_iso": parse_event_datetime(start_time),
        "event_end_time_iso": window[1].isoformat() if window else None,
        "event_phase": current_phase(),
        "poster_url": poster_url,
        **hero_video.hero_media_urls(poster_url),
        "venue": venue,
        "time_range": time_range,
        "general_notes": general_notes,
        "hero_tag_primary": hero_tag_primary,
        "hero_tag_status": hero_tag_status,
        "payment_url": effective_payment_url,
        "payment_enabled": payment_enabled,
        **public_flags(),
        # What guests may still do right now (switch AND phase). The plain *_enabled flags above say what the event
        # offers at all, so the food board stays visible while "Bring a dish" is closed.
        "signup_enabled": guest_enabled("signup_enabled"),
        "track_upload_enabled": guest_enabled("track_upload_enabled"),
        "performer_edits_enabled": guest_enabled("performer_edits_enabled"),
        "food_signup_open": guest_enabled("food_signup_enabled"),
        "allowed_media": get_setting("allowed_media", ["audio", "video"]),
        "setup_completed": bool(get_setting("setup_completed", False)),
        "max_audio_upload_mb": audio_workflow_service.upload_limit_mb(False),
        "max_video_upload_mb": audio_workflow_service.upload_limit_mb(True),
        "max_upload_size_mb": audio_workflow_service.upload_limit_mb(False),
        "allowed_extensions": list(audio_workflow_service.ALLOWED_EXTENSIONS),
        "external_link_url": external_link_url,
        "sheet_url": external_link_url  # pre-rename alias, kept for one release
    }


@router.get("/api/health")
async def health():
    downloader_status = await downloader_client.check_health()
    return {
        "status": "healthy",
        "app": "event-track-manager",
        "downloader": downloader_status
    }
