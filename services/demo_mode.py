"""Create clearly marked demo bookings in a provider's live claim queue."""

from __future__ import annotations

import sqlite3
from uuid import uuid4

from services.routing import rank_facilities

DEMO_ORIGIN = (23.70, 87.29)
SAMPLES = {
    "bn": ("জ্বর ও দুর্বলতা", "পাণ্ডবেশ্বর, পশ্চিমবঙ্গ"),
    "hi": ("बुखार और कमजोरी", "पांडवेश्वर, पश्चिम बंगाल"),
    "en": ("Fever and weakness", "Pandaveswar, West Bengal"),
}
SAMPLE_PHONE = "DEMO-NOT-CALLABLE"


def create_demo_booking(
    db: sqlite3.Connection,
    provider_id: int,
    language: str,
) -> dict[str, object]:
    """Add one fake, language-specific request to this provider's queue."""
    if language not in SAMPLES:
        raise ValueError("language must be bn, hi, or en")

    provider = db.execute(
        "SELECT * FROM providers WHERE id = ? AND verification_status = 'approved'",
        (provider_id,),
    ).fetchone()
    if provider is None:
        raise ValueError("An approved provider account is required")

    hospitals = [
        dict(row)
        for row in db.execute("SELECT * FROM hospitals WHERE is_active = 1").fetchall()
    ]
    linked = [
        hospital
        for hospital in hospitals
        if hospital.get("provider_id") == provider_id
        or hospital["name"].strip().casefold() == provider["facility_name"].strip().casefold()
    ]
    if not linked:
        raise ValueError("No active routing facility is linked to this provider")
    if len(hospitals) < 2:
        raise ValueError("Add at least two active facilities to demonstrate pass escalation")

    ranked = rank_facilities(hospitals, DEMO_ORIGIN, None)
    target_id = linked[0]["id"]
    target = next(item for item in ranked if item["id"] == target_id)
    ordered = [target] + [item for item in ranked if item["id"] != target["id"]]
    symptoms, location = SAMPLES[language]
    call_id = f"demo-{uuid4()}"

    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute(
            """INSERT INTO calls
               (call_id, channel, patient_mobile, patient_phone, from_number,
                seat_confirmed, language, symptoms, location_text, preferred_tier, status)
               VALUES (?, 'demo', ?, ?, 'DEMO-ROTATING-VOICE-LINE', 'yes', ?, ?, ?, NULL, 'booking_created')""",
            (call_id, SAMPLE_PHONE, SAMPLE_PHONE, language, symptoms, location),
        )
        cursor = db.execute(
            """INSERT INTO bookings
               (call_id, channel, patient_phone, language, symptoms, location_text,
                preferred_tier, status, active_hospital_id)
               VALUES (?, 'demo', ?, ?, ?, ?, NULL, 'offered', ?)""",
            (call_id, SAMPLE_PHONE, language, symptoms, location, target["id"]),
        )
        booking_id = cursor.lastrowid
        for position, candidate in enumerate(ordered, start=1):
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
        return {"booking_id": booking_id, "call_id": call_id, "hospital": target["name"]}
    except Exception:
        db.rollback()
        raise
