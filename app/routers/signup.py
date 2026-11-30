import json
import logging
import re
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Request

from app.config import settings, get_setting
from app.features import feature_enabled, require_feature
from app.services.db_service import db_service
from app.services.backup_service import backup_service
from app.privacy import NamePrivacy
from app.utils.name_matcher import split_signer_names
from app.routers.auth import is_admin
from app.schemas import (
    SignupRequest,
    PerformanceUpdateRequest,
    FamilyDishCheckRequest,
    validate_phone,
)

logger = logging.getLogger("signup-router")

router = APIRouter(tags=["signup"])


from app.services.registration_service import registration_service
from app.exceptions import AlreadyRegisteredError, RegistrationError, PerformerLimitReachedError, FoodItemUnavailableError


@router.get("/api/signup/config")
def get_signup_config():
    return registration_service.get_signup_config()


@router.post("/api/signup/family-dish-check")
def check_family_dish(payload: FamilyDishCheckRequest):
    return registration_service.check_family_dish(payload)


@router.post("/api/signup")
def register_participant(payload: SignupRequest):
    try:
        return registration_service.register_participant(payload)
    except FoodItemUnavailableError as ex:
        raise HTTPException(status_code=409, detail=str(ex))
    except AlreadyRegisteredError as ex:
        raise HTTPException(status_code=409, detail=str(ex))
    except (RegistrationError, PerformerLimitReachedError) as ex:
        raise HTTPException(status_code=400, detail=str(ex))


# Public edit limits. Admin edits go through /api/admin/participants and are not constrained by these.
PUBLIC_TRACK_STATUSES = ("Pending", "Acoustic")      # "Uploaded" is set only by the upload workflow
FIELD_LIMITS = {
    "song_title": 150, "movie_name": 150, "partner_name": 100, "partner_age_group": 50, "partner_phone": 40,
    "age_group": 50, "guardian_name": 100, "guardian_phone": 40, "contact_info": 40, "stage_notes": 500,
}


def _allowed_performance_types() -> List[str]:
    types = get_setting("performance_types")
    if isinstance(types, str):
        try:
            types = json.loads(types)
        except Exception:
            types = [t.strip() for t in types.split(",") if t.strip()]
    if not types:
        types = settings.signup.performance_types
    return [str(t) for t in types]


def _canonical_type(value: str) -> str:
    wanted = value.strip().lower()
    return next((t for t in _allowed_performance_types() if t.strip().lower() == wanted), value.strip())


def _validate_public_edit(payload: PerformanceUpdateRequest, old_perf: Dict[str, Any]) -> None:
    """Rejects values the public edit endpoint must never accept (400 with a plain-language reason)."""
    if payload.track_status is not None and payload.track_status.strip() not in PUBLIC_TRACK_STATUSES:
        raise HTTPException(status_code=400, detail=f"Track status must be one of: {', '.join(PUBLIC_TRACK_STATUSES)}.")
    if payload.performance_type is not None:
        allowed = [t.strip().lower() for t in _allowed_performance_types()]
        if payload.performance_type.strip().lower() not in allowed:
            raise HTTPException(status_code=400, detail=f"Performance type must be one of: {', '.join(_allowed_performance_types())}.")
    for field, limit in FIELD_LIMITS.items():
        value = getattr(payload, field, None)
        if isinstance(value, str) and len(value.strip()) > limit:
            raise HTTPException(status_code=400, detail=f"{field.replace('_', ' ').capitalize()} is too long (max {limit} characters).")

    ptype = _canonical_type(payload.performance_type) if payload.performance_type else (old_perf.get("performance_type") or "Solo")
    old_ptype = (old_perf.get("performance_type") or "Solo")
    performer_name = (old_perf.get("performer_name") or "").strip()
    if payload.performance_type and ptype.lower() != "solo" and not feature_enabled("allow_duets"):
        raise HTTPException(status_code=400, detail="Duet and group performances are currently disabled for this event (Solo only).")

    if payload.performance_type and ptype.strip().lower() == "solo" and old_ptype.strip().lower() != "solo" and performer_name:
        max_solo = int(get_setting("max_solo_per_participant", settings.signup.max_solo_per_participant))
        counts = db_service.count_performances_for_performer(performer_name)
        if counts["solo"] >= max_solo:
            raise HTTPException(status_code=400, detail=f"Solo limit exceeded. Maximum allowed is {max_solo} solo performance per participant.")

    # Re-check the duet partner rule whenever the edit touches the type or the partner.
    if ptype.strip().capitalize() == "Duet" and (payload.performance_type or payload.partner_name is not None or payload.partner_phone is not None):
        partner = (payload.partner_name if payload.partner_name is not None else old_perf.get("partner_name")) or ""
        partner = partner.strip()
        if not partner:
            raise HTTPException(status_code=400, detail="Partner name is required for Duet performance.")
        old_partner = (old_perf.get("partner_name") or "").strip()
        if partner.casefold() != old_partner.casefold():
            max_perf = int(get_setting("max_performances_per_participant", settings.signup.max_performances_per_participant))
            for p_name in split_signer_names(partner):
                pcounts = db_service.count_performances_for_performer(p_name)
                if pcounts["total"] >= max_perf:
                    raise HTTPException(status_code=400, detail=f"Registration exceeds limit. Maximum allowed is {max_perf} performance(s) per participant for '{p_name}'.")
        perfs = db_service.get_all_performances()
        registered = {(p.get("performer_name") or "").strip().lower() for p in perfs if p.get("performer_name")}
        registered.update(name.casefold() for p in perfs for name in split_signer_names(p.get("partner_name")))
        if partner.lower() not in registered:
            phone = (payload.partner_phone or "").strip() or (old_perf.get("partner_phone") or "").strip()
            if not validate_phone(phone):
                raise HTTPException(status_code=400, detail=f"A valid 10-digit phone number is required for partner '{partner}'.")


@router.put("/api/signup/performance/{entry_id}")
def update_performance_song(entry_id: str, payload: PerformanceUpdateRequest, request: Request):
    require_feature("performer_edits_enabled", "Performer self-service editing is currently locked for this event.")

    old_perf = db_service.get_performance(entry_id)
    if not old_perf:
        raise HTTPException(status_code=404, detail=f"Performance entry {entry_id} not found")

    edit_verification = get_setting("edit_verification_enabled", getattr(settings.signup, "edit_verification_enabled", False))
    if edit_verification and not is_admin(request):
        supplied_name = (payload.signer_name or payload.performer_name or "").strip()
        supplied_phone = (payload.signer_phone or payload.phone_last4 or payload.contact_info or "").strip()
        stored_name = (old_perf.get("performer_name") or "").strip()
        stored_phone = (old_perf.get("contact_info") or old_perf.get("phone") or "").strip()

        clean_n = lambda v: " ".join(re.sub(r"\([^)]*\)", " ", v or "").split()).casefold()   # as shown on the page
        digits = lambda v: re.sub(r"\D", "", v or "")

        stored_digits = digits(stored_phone)
        stored_last4 = stored_digits[-4:] if len(stored_digits) >= 4 else stored_digits
        supplied_digits = digits(supplied_phone)

        name_matches = bool(clean_n(supplied_name)) and clean_n(supplied_name) == clean_n(stored_name)
        phone_matches = False
        if len(supplied_digits) == 4 and stored_last4:
            phone_matches = (supplied_digits == stored_last4)
        elif len(supplied_digits) >= 4 and stored_digits:
            phone_matches = supplied_digits.endswith(stored_last4) or (len(supplied_digits) >= 10 and supplied_digits[-10:] == stored_digits[-10:])

        if not name_matches or not phone_matches:
            raise HTTPException(status_code=403, detail="Name and phone do not match this performance. Contact an admin for help.")
    if payload.partner_name:
        names = NamePrivacy(db_service.get_all_performances())
        try:
            payload.partner_name = " & ".join(names.resolve_name(name) for name in split_signer_names(payload.partner_name))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    for field in ("age_group", "partner_age_group"):
        value = getattr(payload, field)
        if value is not None and value.strip().casefold() != (old_perf.get(field) or "").strip().casefold():
            raise HTTPException(status_code=403, detail="Ask an organizer to change participant age-group details.")
    _validate_public_edit(payload, old_perf)
    if payload.performance_type:
        payload.performance_type = _canonical_type(payload.performance_type)
    update_kwargs = {
        "song_title": payload.song_title,
        "movie_name": payload.movie_name,
        "partner_name": payload.partner_name,
        "partner_age_group": payload.partner_age_group,
        "partner_phone": payload.partner_phone,
        "performance_type": payload.performance_type,
        "stage_notes": payload.stage_notes,
        "age_group": payload.age_group,
        "guardian_name": payload.guardian_name,
        "guardian_phone": payload.guardian_phone,
        "contact_info": payload.contact_info
    }
    if payload.partner_name is not None and payload.partner_name.strip().casefold() != (old_perf.get("partner_name") or "").strip().casefold():
        roster = db_service.get_all_performances()
        names = NamePrivacy(roster)
        people = split_signer_names(payload.partner_name)
        juniors = [name for name in people if names.is_junior(name)]
        if juniors:
            if len(people) != 1:
                raise HTTPException(status_code=400, detail="Ask an organizer to add group members who are juniors.")
            person = juniors[0]
            primary = next((p for p in roster if (p.get("performer_name") or "").strip().casefold() == person.casefold() and (p.get("age_group") or "").strip().casefold() == "junior"), None)
            partner = next((p for p in roster if len(split_signer_names(p.get("partner_name"))) == 1 and split_signer_names(p.get("partner_name"))[0].casefold() == person.casefold() and (p.get("partner_age_group") or "").strip().casefold() == "junior"), None)
            guardian_name = (primary or {}).get("guardian_name") or (partner or {}).get("partner_guardian_name") or ""
            guardian_phone = (primary or {}).get("guardian_phone") or (partner or {}).get("partner_guardian_phone") or ""
            if not guardian_name or not guardian_phone:
                raise HTTPException(status_code=400, detail="The selected junior partner's guardian details are missing. Please contact an organizer.")
            update_kwargs.update(partner_age_group="Junior", partner_guardian_name=guardian_name, partner_guardian_phone=guardian_phone)
    # Phones are never returned to the public hub, so blank values mean "unchanged".
    for private_field in ("partner_phone", "guardian_phone", "contact_info", "guardian_name"):
        if not (update_kwargs.get(private_field) or "").strip():
            update_kwargs.pop(private_field, None)
    if payload.track_status is not None:
        update_kwargs["track_status"] = payload.track_status
    elif payload.is_acoustic is not None:
        update_kwargs["track_status"] = "Acoustic" if payload.is_acoustic else "Pending"

    success = db_service.update_performance_details(
        entry_id,
        **update_kwargs
    )
    if not success:
        raise HTTPException(status_code=404, detail=f"Performance entry {entry_id} not found")

    backup_service.trigger_backup()

    changes = []
    if payload.song_title is not None and payload.song_title != (old_perf.get("song_title") or ""):
        changes.append(f"Song: '{old_perf.get('song_title') or 'TBD'}' -> '{payload.song_title}'")
    if payload.movie_name is not None and payload.movie_name != (old_perf.get("movie_name") or ""):
        changes.append(f"Movie: '{payload.movie_name}'")
    if payload.partner_name is not None and payload.partner_name != (old_perf.get("partner_name") or ""):
        changes.append(f"Partner: '{payload.partner_name}'")
    if payload.stage_notes is not None and payload.stage_notes != (old_perf.get("stage_notes") or ""):
        changes.append("Stage notes updated")
    change_summary = "; ".join(changes) if changes else f"Performance details updated for {entry_id}"
    dump_dict = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
    db_service.log_activity(
        action_type="performance_update",
        performer_name=old_perf.get("performer_name", "Participant"),
        entry_id=entry_id,
        summary=change_summary,
        details=json.dumps({k: v for k, v in dump_dict.items() if v is not None}),
        source="performer_hub"
    )

    return {"status": "success", "entry_id": entry_id}
