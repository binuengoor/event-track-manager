"""Event phase (Upcoming -> Live -> Finished), computed from the event start time and the end of the time range.

The phase is never stored: it follows the clock, so nothing has to be switched by hand on the night.
Guests get the admin feature switch AND the phase (see ``PHASE_CLOSES``); the admin switches stay as overrides
that close things early. A start time that cannot be read means the phase is "upcoming" (nothing closes by surprise).
"""
import re
import zoneinfo
from datetime import datetime, timedelta
from typing import Optional, Tuple

from app.config import get_setting, parse_event_datetime, settings

UPCOMING, LIVE, FINISHED = "upcoming", "live", "finished"
DEFAULT_DURATION = timedelta(hours=5)  # same default the home page countdown has always used

# Guest-facing features the phase closes. Anything not listed follows its admin switch alone.
PHASE_CLOSES = {
    "signup_enabled": (LIVE, FINISHED),
    "food_signup_enabled": (LIVE, FINISHED),
    "track_upload_enabled": (LIVE, FINISHED),
    "payment_enabled": (LIVE, FINISHED),
    "performer_edits_enabled": (FINISHED,),
}

_TIME = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*([AaPp])\.?[Mm]\.?")


def event_start_text() -> Optional[str]:
    return get_setting("event_start_time") or get_setting("event_date_time") or settings.event.start_time


def event_time_range_text() -> Optional[str]:
    return get_setting("time_range") or get_setting("event_time_range") or settings.event.time_range


def _tz():
    try:
        return zoneinfo.ZoneInfo(settings.event.timezone or "America/New_York")
    except Exception:
        return zoneinfo.ZoneInfo("America/New_York")


def _parse_start(text: Optional[str]) -> Optional[datetime]:
    iso = parse_event_datetime(text, getattr(_tz(), "key", "America/New_York"))
    if not iso:
        return None
    try:
        parsed = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=_tz())


def event_window() -> Optional[Tuple[datetime, datetime]]:
    """(start, end) as aware datetimes, or None when no start time can be read.

    The end is the last clock time in the time range ("5:00 PM - 9:00 PM EDT"), on the start day (next day if it is
    not after the start); with no readable range it is the start plus five hours."""
    start = _parse_start(event_start_text())
    if start is None:
        return None
    end = None
    times = _TIME.findall(event_time_range_text() or "")
    if len(times) >= 2:
        hour, minute, meridiem = times[-1]
        if 1 <= int(hour) <= 12 and int(minute or 0) < 60:
            hour24 = int(hour) % 12 + (12 if meridiem.lower() == "p" else 0)
            local = start.astimezone(_tz())
            end = local.replace(hour=hour24, minute=int(minute or 0), second=0, microsecond=0)
            if end <= local:
                end += timedelta(days=1)
    return start, end or start + DEFAULT_DURATION


def current_phase(now: Optional[datetime] = None) -> str:
    window = event_window()
    if window is None:
        return UPCOMING
    now = now or datetime.now(window[0].tzinfo)
    if now < window[0]:
        return UPCOMING
    return LIVE if now < window[1] else FINISHED


def phase_allows(feature: str, phase: Optional[str] = None) -> bool:
    return (phase or current_phase()) not in PHASE_CLOSES.get(feature, ())
