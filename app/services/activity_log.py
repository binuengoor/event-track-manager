"""One small helper for the admin activity log: friendly names, before -> after values, local time.

Call sites add a single line, e.g. ``activity_log.log_console("console_cue", act_label(id), entry_id=id)``.
Actor stays "Admin" (the console is admin-only); console actions get source "admin:console". No login names.
Values are shortened and secrets (PINs, passcodes, tokens) are never written.
"""
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict

logger = logging.getLogger("activity-log")

ACTION_NAMES = {
    "setting_change": "Changed setting",
    "feature_toggle": "Switched feature",
    "console_cue": "Cued act",
    "console_uncue": "Uncued act",
    "console_status": "Changed act status",
    "console_reorder": "Reordered running order",
    "console_save_order": "Saved running order",
    "console_notes": "Edited stage notes",
    "export_run": "Exported data",
    "export_download": "Downloaded export",
    "snapshot_download": "Downloaded snapshot",
    "backup_run": "Ran backup",
    "event_create": "Created event",
}

SETTING_LABELS = {
    "signup_enabled": "Sign-ups open", "food_signup_enabled": "Food sign-ups open",
    "track_upload_enabled": "Track uploads open", "stage_performances_enabled": "Stage performances",
    "allow_duets": "Duets allowed", "performer_edits_enabled": "Performers can edit",
    "edit_verification_enabled": "Edit verification", "live_display_enabled": "Live display on",
    "dashboard_enabled": "Dashboard on", "console_enabled": "Sound console on",
    "payment_enabled": "Payments tracked", "backup_enabled": "Backups on",
    "shorten_junior_names": "Shorten junior names",
    "max_performances_per_participant": "Max performances per person", "max_solo_per_participant": "Max solos per person",
    "max_audio_upload_mb": "Max audio upload (MB)", "max_video_upload_mb": "Max video upload (MB)",
    "performance_types": "Performance types", "console_extra_columns": "Console extra columns",
    "allowed_media": "Allowed media", "event_name": "Event name", "event_subtitle": "Event subtitle",
    "event_date_time": "Event date and time", "event_start_time": "Start time", "event_venue": "Venue",
    "event_time_range": "Time range", "general_notes": "General notes", "payment_url": "Payment link",
    "external_link_url": "External link", "announcement": "Announcement", "header_brand_title": "Header title",
    "header_brand_subtitle": "Header subtitle", "event_poster_url": "Poster URL", "doors_open_time": "Doors open",
    "food_serving_note": "Food serving note", "post_event_link_url": "Post-event link",
    "event_passcode": "Event passcode", "live_order_by": "Live order", "active_preset": "Preset",
}
FEATURE_KEYS = {
    "signup_enabled", "food_signup_enabled", "track_upload_enabled", "stage_performances_enabled", "allow_duets",
    "performer_edits_enabled", "edit_verification_enabled", "live_display_enabled", "dashboard_enabled",
    "console_enabled", "payment_enabled", "backup_enabled", "shorten_junior_names",
}
SKIP_KEYS = {"wizard_step", "wizard_draft", "setup_completed"}
_SECRET_HINTS = ("pin", "passcode", "password", "token", "secret", "api_key")
MAX_VALUE = 80


def is_secret(key: str) -> bool:
    k = (key or "").lower()
    return any(h in k for h in _SECRET_HINTS)


def fmt_value(value: Any) -> str:
    if value is None or value == "":
        return "(empty)"
    if isinstance(value, bool):
        return "on" if value else "off"
    if isinstance(value, (list, tuple)):
        value = ", ".join(str(v) for v in value) or "(empty)"
    elif isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return "on" if value.strip().lower() == "true" else "off"
    text = " ".join(str(value).split())
    return text if len(text) <= MAX_VALUE else text[:MAX_VALUE - 1] + "…"


def log_change(action: str, label: str, before: Any = None, after: Any = None, *,
               entry_id: str = "", source: str = "admin", secret: bool = False) -> str:
    """Writes one activity row: '<Friendly action>: <label>[: before → after]'. Never raises."""
    try:
        from app.services.db_service import db_service
        name = ACTION_NAMES.get(action, action.replace("_", " ").capitalize())
        has_values = before is not None or after is not None
        b, a = ("(hidden)", "(changed)") if secret else (fmt_value(before), fmt_value(after))
        summary = f"{name}: {label}" + (f": {b} → {a}" if has_values else "")
        details = json.dumps({"label": label, "before": b, "after": a}) if has_values else ""
        return db_service.log_activity(action_type=action, performer_name="", summary=summary,
                                       entry_id=entry_id, details=details, source=source, role="admin")
    except Exception as ex:  # logging must never break the action itself
        logger.error("activity log failed: %s", ex)
        return ""


def log_console(action: str, label: str, before: Any = None, after: Any = None, entry_id: str = "") -> str:
    return log_change(action, label, before, after, entry_id=entry_id, source="console")


def act_label(entry_id: str) -> str:
    """'Performer - Song (ID)' for an act, for console log lines."""
    try:
        from app.services.db_service import db_service
        p = db_service.get_performance(entry_id) or {}
        name = " - ".join(x for x in (p.get("performer_name") or "", p.get("song_title") or "") if x)
        return f"{name} ({entry_id})" if name else entry_id
    except Exception:
        return entry_id


def act_status(entry_id: str) -> str:
    try:
        from app.services.db_service import db_service
        return (db_service.get_performance(entry_id) or {}).get("status") or ""
    except Exception:
        return ""


def current_settings(keys) -> Dict[str, Any]:
    """Current values for keys (DB first, then config default). Call BEFORE a settings write."""
    from app.config import get_setting
    return {k: get_setting(k) for k in keys if k not in SKIP_KEYS}


def log_settings_changes(before: Dict[str, Any], after: Dict[str, Any]) -> None:
    """One row per setting whose value actually changed."""
    for key, new in after.items():
        if key in SKIP_KEYS or key not in before:
            continue
        old = before[key]
        if fmt_value(old) == fmt_value(new) and not is_secret(key):
            continue
        log_change("feature_toggle" if key in FEATURE_KEYS else "setting_change",
                   SETTING_LABELS.get(key, key.replace("_", " ").capitalize()), old, new, secret=is_secret(key))


def format_local(value: Any) -> str:
    """'Nov 8, 2026 11:35 PM' in the event's time zone. Accepts an ISO string (UTC if naive) or a datetime."""
    try:
        from zoneinfo import ZoneInfo
        from app.config import settings
        dt = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt = dt.astimezone(ZoneInfo(settings.event.timezone or "America/New_York"))
        return re.sub(r"(?<=\s)0(?=\d)", "", dt.strftime("%b %d, %Y %I:%M %p"))
    except Exception:
        return str(value or "")
