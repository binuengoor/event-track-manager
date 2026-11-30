import re
from datetime import datetime
from typing import Optional, List, Dict, Any
from urllib.parse import urlsplit
from pydantic import BaseModel, Field

# One set of limits for sign-up, guest edit and admin edit. Names and titles share 150.
NAME_TITLE_LIMIT = 150
FIELD_LIMITS = {
    "performer_name": NAME_TITLE_LIMIT, "song_title": NAME_TITLE_LIMIT, "movie_name": NAME_TITLE_LIMIT,
    "partner_name": 100, "partner_age_group": 50, "partner_phone": 40,
    "age_group": 50, "guardian_name": 100, "guardian_phone": 40, "contact_info": 40, "stage_notes": 500,
    "dish_description": NAME_TITLE_LIMIT,
}
VALID_STATUSES = ("Uploaded", "Upcoming", "Reset", "Performed", "Done", "Skipped", "On Hold", "On Stage", "Live")


def check_field_limits(values: Dict[str, Any]) -> None:
    """Raises ValueError (plain-language reason) when a known text field is too long."""
    for field, limit in FIELD_LIMITS.items():
        value = values.get(field)
        if isinstance(value, str) and len(value.strip()) > limit:
            raise ValueError(f"{field.replace('_', ' ').capitalize()} is too long (max {limit} characters).")


def check_http_url(value: Optional[str], label: str, allow_relative: bool = False) -> str:
    """Returns the trimmed URL if blank or http(s); raises ValueError otherwise (blocks javascript: and friends)."""
    v = (value or "").strip()
    if not v:
        return ""
    if len(v) > 2048:
        raise ValueError(f"{label} cannot exceed 2048 characters.")
    message = f"{label} must be a valid HTTP or HTTPS URL."
    if any(ch.isspace() or ord(ch) < 32 for ch in v):
        raise ValueError(message)
    if allow_relative and v.startswith("/") and not v.startswith("//"):
        return v
    try:
        parts = urlsplit(v)
        valid = (parts.scheme.lower() in ("http", "https") and bool(parts.hostname)
                 and parts.username is None and parts.password is None)
        _ = parts.port
    except ValueError:
        valid = False
    if not valid:
        raise ValueError(message)
    return v


_EVENT_DATETIME_FORMATS = (
    "%m-%d-%Y %I:%M%p", "%m-%d-%Y %I:%M %p", "%m/%d/%Y %I:%M%p", "%m/%d/%Y %I:%M %p",
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M",
)


def check_event_datetime(value: Optional[str], label: str) -> str:
    """Returns the trimmed value if blank or a date/time the app can parse; raises ValueError otherwise."""
    v = (value or "").strip()
    if not v:
        return ""
    for fmt in _EVENT_DATETIME_FORMATS:
        try:
            datetime.strptime(v, fmt)
            return v
        except ValueError:
            continue
    try:
        datetime.fromisoformat(v.replace("Z", "+00:00"))
        return v
    except ValueError:
        pass
    raise ValueError(f"{label} is not a valid date and time. Use MM-DD-YYYY HH:MMAM, for example 09-19-2026 05:00PM.")


def check_running_order(items: List[Dict[str, Any]]) -> None:
    """Raises ValueError when a reorder payload has non-positive or duplicate numbers, or repeated entries."""
    seen_numbers: set = set()
    seen_ids: set = set()
    for item in items:
        number, entry_id = item["sequence_order"], item["entry_id"]
        if number < 1:
            raise ValueError("Running-order numbers must be 1 or higher.")
        if number in seen_numbers:
            raise ValueError(f"Running-order number {number} is used more than once.")
        if entry_id in seen_ids:
            raise ValueError(f"Entry {entry_id} appears more than once in the running order.")
        seen_numbers.add(number)
        seen_ids.add(entry_id)


def normalize_phone_digits(phone: Optional[str]) -> str:
    """Returns the last 10 digits of a phone number, or empty string if fewer than 10."""
    if not phone:
        return ""
    digits = re.sub(r"\D", "", str(phone))
    return digits[-10:] if len(digits) >= 10 else ""


def validate_phone(phone: Optional[str]) -> bool:
    """Validates that a phone number contains at least 10 digits."""
    return bool(normalize_phone_digits(phone))


class LoginRequest(BaseModel):
    pin: str


class StatusUpdateRequest(BaseModel):
    status: str


class AnnouncementRequest(BaseModel):
    text: str = ""


class PerformanceNotesRequest(BaseModel):
    notes: str = ""


class PerformanceSignupItem(BaseModel):
    performance_type: str = "Solo"
    song_title: Optional[str] = ""
    movie_name: Optional[str] = ""
    partner_name: Optional[str] = None
    partner_same_person: Optional[bool] = None
    partner_age_group: Optional[str] = None
    partner_phone: Optional[str] = ""
    partner_guardian_name: Optional[str] = ""
    partner_guardian_phone: Optional[str] = ""
    stage_notes: Optional[str] = ""
    is_acoustic: bool = False


class FoodSignupItem(BaseModel):
    item_id: str
    dish_description: Optional[str] = ""
    share_existing: bool = False
    family_phone_last4: Optional[str] = ""


class FamilyDishCheckRequest(BaseModel):
    guardian_name: Optional[str] = ""
    guardian_phone: Optional[str] = ""
    contact_info: Optional[str] = ""


class SignupRequest(BaseModel):
    performer_name: str
    contact_info: Optional[str] = ""
    age_group: Optional[str] = ""
    guardian_name: Optional[str] = ""
    guardian_phone: Optional[str] = ""
    registration_type: Optional[str] = "performer"
    performances: List[PerformanceSignupItem] = []
    food_signup: Optional[FoodSignupItem] = None


class PerformanceUpdateRequest(BaseModel):
    song_title: Optional[str] = None
    movie_name: Optional[str] = None
    partner_name: Optional[str] = None
    partner_age_group: Optional[str] = None
    partner_phone: Optional[str] = None
    performance_type: Optional[str] = None
    stage_notes: Optional[str] = None
    age_group: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_phone: Optional[str] = None
    contact_info: Optional[str] = None
    is_acoustic: Optional[bool] = None
    track_status: Optional[str] = None
    signer_name: Optional[str] = None
    signer_phone: Optional[str] = None
    performer_name: Optional[str] = None
    phone_last4: Optional[str] = None


class AdminParticipantUpdateRequest(BaseModel):
    performer_name: Optional[str] = None
    age_group: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_phone: Optional[str] = None
    contact_info: Optional[str] = None
    phone: Optional[str] = None
    performance_type: Optional[str] = None
    partner_name: Optional[str] = None
    partner_age_group: Optional[str] = None
    partner_phone: Optional[str] = None
    song_title: Optional[str] = None
    movie_name: Optional[str] = None
    sequence_order: Optional[int] = None
    track_status: Optional[str] = None
    performance_status: Optional[str] = None
    stage_notes: Optional[str] = None
    food_item_id: Optional[str] = None


class AddPerformanceRequest(BaseModel):
    performer_name: str
    performance_type: str = "Solo"
    song_title: str = ""
    movie_name: Optional[str] = ""
    partner_name: Optional[str] = ""
    partner_age_group: Optional[str] = None
    partner_phone: Optional[str] = ""
    stage_notes: Optional[str] = ""
    is_acoustic: bool = False


class PerformerRenameRequest(BaseModel):
    old_name: str
    new_name: str


class FoodClaimRequest(BaseModel):
    item_id: str
    signer_name: str
    dish_description: Optional[str] = ""
    signer_phone: Optional[str] = ""


class FoodUpdateRequest(BaseModel):
    item_id: Optional[str] = None
    dish_description: Optional[str] = None
    signer_name: Optional[str] = None
    signer_phone: Optional[str] = None


class FoodOwnershipProof(BaseModel):
    signer_name: Optional[str] = None
    signer_phone: Optional[str] = None


class FoodGroupCreateRequest(BaseModel):
    name: str


class FoodGroupUpdateRequest(BaseModel):
    name: Optional[str] = None
    display_order: Optional[int] = None


class FoodGroupReorderRequest(BaseModel):
    ordered_ids: List[str]


class FoodItemCreateRequest(BaseModel):
    name: str
    group_id: str


class FoodItemUpdateRequest(BaseModel):
    name: Optional[str] = None
    group_id: Optional[str] = None
    display_order: Optional[int] = None
    signer_name: Optional[str] = None
    signer_phone: Optional[str] = None
    dish_description: Optional[str] = None
    release_claim: bool = False


class FoodServingNoteRequest(BaseModel):
    text: str


class FoodToggleRequest(BaseModel):
    enabled: bool


class SignupToggleRequest(BaseModel):
    enabled: bool


class SequenceItem(BaseModel):
    entry_id: str
    sequence_order: int


class ReorderRequest(BaseModel):
    items: List[SequenceItem]
    save_files: bool = False
    push_to_sheet: Optional[bool] = None  # pre-rename alias of save_files, kept for one release

    @property
    def should_save_files(self) -> bool:
        return bool(self.save_files or self.push_to_sheet)


class PerformanceEntry(BaseModel):
    entry_id: str
    performer_name: str
    performance_type: str = "Solo"
    partner_name: Optional[str] = None
    contact_info: Optional[str] = None
    song_title: str
    movie_name: Optional[str] = None
    sequence_order: Optional[int] = None
    performance_status: str = "Upcoming"
    track_status: str = "Pending"
    duration: Optional[str] = None
    track_version: Optional[str] = None
    track_file: Optional[str] = None
    last_updated: Optional[str] = None
    row_index: int = 0
    is_song_name_missing: bool = False
    extra_tags: List[str] = []
    stage_notes: Optional[str] = ""
    age_group: Optional[str] = ""
    guardian_name: Optional[str] = ""
    guardian_phone: Optional[str] = ""
    partner_age_group: Optional[str] = ""
    partner_phone: Optional[str] = ""
    created_via: Optional[str] = "signup"
    media_type: Optional[str] = "audio"
