"""Health request validation and expiry helpers for the shared booking queue."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Mapping
from uuid import uuid4

import sqlite3

from .gnani_webhook import process_gnani_call

LANGUAGES = {"bn", "hi", "en"}
TIERS = {"affordable", "government", "private"}


def create_health_request(db: sqlite3.Connection, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Create a ten-minute web request using the call webhook booking queue."""
    patient_name = _required_text(payload.get("patient_name"), "patient_name", 120)
    patient_phone = _required_text(payload.get("patient_phone"), "patient_phone", 40)
    if sum(character.isdigit() for character in patient_phone) < 7:
        raise ValueError("patient_phone must contain at least 7 digits")
    symptoms = _required_text(payload.get("symptoms"), "symptoms", 4000)
    city = _required_text(payload.get("city"), "city", 500)
    language = str(payload.get("language", "en")).strip().lower()
    preferred_tier = str(payload.get("preferred_tier") or "").strip().lower() or None
    if language not in LANGUAGES:
        raise ValueError("language must be bn, hi, or en")
    if preferred_tier is not None and preferred_tier not in TIERS:
        raise ValueError("preferred_tier must be affordable, government, or private")

    created_at = datetime.now(timezone.utc).replace(microsecond=0)
    expires_at = created_at + timedelta(minutes=10)
    call_id = f"web-health-{uuid4()}"
    result = process_gnani_call(
        db,
        {
            "call_id": call_id,
            "channel": "web_direct",
            "patient_name": patient_name,
            "urgency_level": str(payload.get("urgency_level") or "").strip()[:40],
            "patient_phone": patient_phone,
            "from_number": "",
            "seat_confirmed": "yes",
            "language": language,
            "symptoms": symptoms,
            "location_text": city,
            "preferred_tier": preferred_tier,
            "created_at": created_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "expires_at": expires_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
            "request_status": "pending_claim",
        },
    )
    if not result.get("candidate_count"):
        raise ValueError("No active facilities are available for this location")
    return result


def expire_pending_requests(db: sqlite3.Connection, *, now: datetime | None = None) -> int:
    """Expire timed-out web requests and close their active queue offers."""
    instant = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    timestamp = instant.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    cursor = db.execute(
        """UPDATE bookings
           SET status = 'exhausted', active_hospital_id = NULL,
               request_status = 'expired', updated_at = CURRENT_TIMESTAMP
           WHERE request_status IN ('pending_claim', 'passed')
             AND expires_at IS NOT NULL AND expires_at <= ?
             AND status IN ('offered', 'exhausted')""",
        (timestamp,),
    )
    return cursor.rowcount


def _required_text(value: Any, field: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")
    result = value.strip()
    if len(result) > limit:
        raise ValueError(f"{field} is too long")
    return result
