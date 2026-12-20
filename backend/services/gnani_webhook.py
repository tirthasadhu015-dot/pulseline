"""Validate Gnani call events and create an idempotent booking candidate queue."""

from __future__ import annotations

import sqlite3
from typing import Any, Mapping

from .routing import geocode_address, rank_facilities

LOCAL_FALLBACK = (23.70, 87.29)  # Pandaveswar area, used when geocoding is unavailable.
LANGUAGES = {"bn", "hi", "en"}
TIERS = {"affordable", "government", "private"}


def _text(value: Any, field: str, limit: int, *, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text")
    value = value.strip()
    if required and not value:
        raise ValueError(f"{field} is required")
    if len(value) > limit:
        raise ValueError(f"{field} is too long")
    return value


def process_gnani_call(db: sqlite3.Connection, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Record a call once and, on a confirmed seat, create at most one booking.

    `patient_phone` is the patient's real number. `from_number` is retained as
    call metadata only and is never used to populate either patient phone column.
    Repeated call IDs return the original result without modifying that record.
    """
    call_id = _text(payload.get("call_id"), "call_id", 160, required=True)
    channel = _text(payload.get("channel", "voice"), "channel", 16).lower()
    patient_phone = _text(payload.get("patient_phone"), "patient_phone", 40, required=True)
    from_number = _text(payload.get("from_number"), "from_number", 40)
    seat_confirmed = _text(payload.get("seat_confirmed"), "seat_confirmed", 8).lower()
    language = _text(payload.get("language"), "language", 2).lower()
    patient_name = _text(payload.get("patient_name"), "patient_name", 120)
    urgency_level = _text(payload.get("urgency_level"), "urgency_level", 40)
    expires_at = _text(payload.get("expires_at"), "expires_at", 40) or None
    created_at = _text(payload.get("created_at"), "created_at", 40) or None
    request_status = _text(payload.get("request_status"), "request_status", 24) or None
    symptoms_value = payload.get("symptoms", "")
    if isinstance(symptoms_value, list):
        symptoms_value = ", ".join(str(item).strip() for item in symptoms_value)
    symptoms = _text(symptoms_value, "symptoms", 4000)
    location_text = _text(payload.get("location_text"), "location_text", 500)
    preferred_value = payload.get("preferred_tier")
    preferred_tier = _text(preferred_value, "preferred_tier", 32).lower() or None

    if seat_confirmed not in {"yes", "no"}:
        raise ValueError("seat_confirmed must be 'yes' or 'no'")
    if channel not in {"voice", "web", "demo", "web_direct", "tollfree_forwarded", "web_call_request"}:
        raise ValueError("channel is not supported")
    if language not in LANGUAGES:
        raise ValueError("language must be one of bn, hi, or en")
    if preferred_tier is not None and preferred_tier not in TIERS:
        raise ValueError("preferred_tier must be affordable, government, or private")
    if request_status is not None and request_status not in {
        "pending_claim", "claimed", "passed", "expired", "completed"
    }:
        raise ValueError("request_status is invalid")

    origin = geocode_address(location_text, LOCAL_FALLBACK) if location_text else LOCAL_FALLBACK

    # Acquire the write lock before checking the call_id so concurrent retries
    # cannot race into separate booking inserts.
    db.execute("BEGIN IMMEDIATE")
    try:
        existing = db.execute(
            """SELECT c.call_id, c.patient_phone, b.id AS booking_id, b.status AS booking_status
               FROM calls c LEFT JOIN bookings b ON b.call_id = c.call_id
               WHERE c.call_id = ?""",
            (call_id,),
        ).fetchone()
        if existing is not None:
            db.commit()
            return {
                "call_id": call_id,
                "duplicate": True,
                "booking_id": existing["booking_id"],
                "booking_status": existing["booking_status"],
            }

        call_channel = (
            "web" if channel in {"web_direct", "web_call_request"}
            else "voice" if channel == "tollfree_forwarded"
            else channel
        )
        db.execute(
            """INSERT INTO calls
               (call_id, channel, patient_mobile, patient_phone, from_number, seat_confirmed,
                language, symptoms, location_text, preferred_tier, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                call_id,
                call_channel,
                patient_phone,
                patient_phone,
                from_number or None,
                seat_confirmed,
                language,
                symptoms,
                location_text,
                preferred_tier,
                "booking_created" if seat_confirmed == "yes" else "seat_declined",
            ),
        )
        if seat_confirmed == "no":
            db.commit()
            return {"call_id": call_id, "duplicate": False, "booking_id": None, "booking_status": None}

        hospitals = [
            dict(row)
            for row in db.execute(
                "SELECT * FROM hospitals WHERE is_active = 1"
            ).fetchall()
        ]
        candidates = rank_facilities(hospitals, origin, preferred_tier)
        first_hospital_id = candidates[0]["id"] if candidates else None
        status = "offered" if candidates else "exhausted"
        cursor = db.execute(
            """INSERT INTO bookings
               (call_id, channel, patient_name, patient_phone, urgency_level, language, symptoms, location_text,
                preferred_tier, status, active_hospital_id, expires_at, request_status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP))""",
            (
                call_id,
                channel,
                patient_name or None,
                patient_phone,
                urgency_level or None,
                language,
                symptoms,
                location_text,
                preferred_tier,
                status,
                first_hospital_id,
                expires_at,
                request_status,
                created_at,
            ),
        )
        booking_id = cursor.lastrowid
        for position, candidate in enumerate(candidates, start=1):
            db.execute(
                """INSERT INTO booking_candidates
                   (booking_id, hospital_id, position, distance_km, status)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    booking_id,
                    candidate["id"],
                    position,
                    candidate["distance_km"],
                    "offered" if position == 1 else "waiting",
                ),
            )
        db.commit()
        return {
            "call_id": call_id,
            "duplicate": False,
            "booking_id": booking_id,
            "booking_status": status,
            "candidate_count": len(candidates),
        }
    except Exception:
        db.rollback()
        raise
