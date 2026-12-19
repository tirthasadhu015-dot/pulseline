"""Run a local, no-phone simulation of the Gnani webhook and booking flow.

Run from the project root with:
    python backend/scripts/simulate_gnani_call.py

The script uses Flask's test client, a temporary SQLite database, and fixed local
coordinates. It does not call a live telephony or geocoding service.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app import create_app
from backend.db.connection import get_db

ORIGIN = (23.70, 87.29)


class SimulationConfig:
    SECRET_KEY = "local-gnani-simulation"
    DATABASE_PATH = ""
    DEBUG = True
    TESTING = True
    ADMIN_USERNAME = ""
    ADMIN_PASSWORD = ""
    GNANI_WEBHOOK_SECRET = ""
    LLM_FALLBACK_URL = ""
    LLM_FALLBACK_API_KEY = ""
    PILOT_HELPLINE = ""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def seed_simulation_data(app) -> dict[str, int]:
    """Insert three local sample tiers and approved provider accounts."""
    with app.app_context():
        db = get_db()
        definitions = [
            ("Simulation Affordable Hospital", "affordable", 0.0, 23.7010),
            ("Simulation Government Hospital", "government", 0.0, 23.7020),
            ("Simulation Private Hospital", "private", 1.5, 23.7030),
        ]
        provider_ids = {}
        for name, tier, commission_rate, latitude in definitions:
            db.execute(
                """INSERT INTO hospitals (name, tier, commission_rate, latitude, longitude)
                   VALUES (?, ?, ?, ?, ?)""",
                (name, tier, commission_rate, latitude, 87.29),
            )
            facility_type = "government" if tier == "government" else "private"
            cursor = db.execute(
                """INSERT INTO providers
                   (facility_name, provider_kind, username, password_hash, facility_type,
                    tier, commission_rate, verification_status)
                   VALUES (?, 'hospital', ?, 'simulation-only', ?, ?, ?, 'approved')""",
                (
                    name,
                    f"sim-{tier}-{uuid4().hex[:8]}",
                    facility_type,
                    tier,
                    max(1.0, commission_rate) if facility_type == "private" else 0.0,
                ),
            )
            provider_ids[name] = cursor.lastrowid
            db.execute(
                "UPDATE hospitals SET provider_id = ? WHERE name = ?",
                (cursor.lastrowid, name),
            )
        db.commit()
        return provider_ids


def submit_webhook(client, *, call_id: str, preferred_tier: str | None, language: str, pool_number: int):
    payload = {
        "call_id": call_id,
        "from_number": f"+1-555-010{pool_number}",
        "patient_phone": f"+91-90000-000{pool_number}",
        "seat_confirmed": "yes",
        "language": language,
        "symptoms": "fever and weakness",
        "location_text": "Pandaveswar, West Bengal",
        "preferred_tier": preferred_tier,
    }
    with patch("backend.services.gnani_webhook.geocode_address", return_value=ORIGIN):
        first = client.post("/webhooks/gnani-call", json=payload)
        duplicate = client.post("/webhooks/gnani-call", json=payload)
    require(first.status_code == 200, f"Webhook returned {first.status_code}: {first.get_data(as_text=True)}")
    require(duplicate.status_code == 200, f"Duplicate webhook returned {duplicate.status_code}")
    first_data, duplicate_data = first.get_json(), duplicate.get_json()
    require(first_data.get("duplicate") is False, "First webhook was unexpectedly marked duplicate")
    require(duplicate_data.get("duplicate") is True, "Second webhook was not marked duplicate")
    require(first_data.get("booking_id") == duplicate_data.get("booking_id"), "Duplicate returned a different booking")

    with client.application.app_context():
        db = get_db()
        call_count = db.execute("SELECT COUNT(*) FROM calls WHERE call_id = ?", (call_id,)).fetchone()[0]
        booking_count = db.execute("SELECT COUNT(*) FROM bookings WHERE call_id = ?", (call_id,)).fetchone()[0]
        saved = db.execute(
            "SELECT patient_phone, patient_mobile, from_number FROM calls WHERE call_id = ?",
            (call_id,),
        ).fetchone()
    require(call_count == 1 and booking_count == 1, "Duplicate webhook created duplicate rows")
    require(saved["patient_phone"] == payload["patient_phone"], "Patient phone was not preserved")
    require(saved["patient_mobile"] == payload["patient_phone"], "Legacy patient mobile field was overwritten")
    require(saved["from_number"] == payload["from_number"], "Rotating outbound number metadata was not retained")
    return first_data["booking_id"]


def ordered_candidate_tiers(app, booking_id: int) -> list[str]:
    with app.app_context():
        return [
            row[0]
            for row in get_db().execute(
                """SELECT h.tier FROM booking_candidates c
                   JOIN hospitals h ON h.id = c.hospital_id
                   WHERE c.booking_id = ? ORDER BY c.position""",
                (booking_id,),
            ).fetchall()
        ]


def provider_action(client, provider_id: int, booking_id: int, action: str):
    csrf = f"simulation-{uuid4().hex}"
    with client.session_transaction() as session:
        session.clear()
        session["account_type"] = "provider"
        session["account_id"] = provider_id
        session["_csrf_token"] = csrf
    return client.post(
        f"/provider/api/bookings/{booking_id}/{action}",
        headers={"X-CSRF-Token": csrf},
    )


def simulate() -> None:
    database_path = ROOT / f".gnani-simulation-{uuid4().hex}.sqlite3"
    try:
        config = type(
            "LocalSimulationConfig",
            (SimulationConfig,),
            {"DATABASE_PATH": str(database_path)},
        )
        app = create_app(config)
        providers = seed_simulation_data(app)
        client = app.test_client()

        explicit_id = f"sim-explicit-{uuid4()}"
        explicit_booking = submit_webhook(
            client,
            call_id=explicit_id,
            preferred_tier="private",
            language="bn",
            pool_number=1,
        )
        explicit_tiers = ordered_candidate_tiers(app, explicit_booking)
        require(explicit_tiers == ["private", "affordable", "government"], f"Unexpected explicit preference order: {explicit_tiers}")
        print("[PASS] Explicit private preference ranks private first")
        print("[PASS] Replaying the explicit call_id creates one call and one booking")
        print("[PASS] Rotating from_number does not replace patient_phone")

        first_pass = provider_action(
            client, providers["Simulation Private Hospital"], explicit_booking, "pass"
        )
        require(first_pass.status_code == 200, f"Explicit Reject & Pass failed: {first_pass.get_data(as_text=True)}")
        require(first_pass.get_json().get("next_hospital") == "Simulation Affordable Hospital", "Explicit preference did not escalate to the next ranked candidate")
        print("[PASS] Reject & Pass advances the explicit-preference queue")

        government_id = f"sim-government-{uuid4()}"
        government_booking = submit_webhook(
            client,
            call_id=government_id,
            preferred_tier="government",
            language="en",
            pool_number=3,
        )
        government_tiers = ordered_candidate_tiers(app, government_booking)
        require(government_tiers == ["government", "affordable", "private"], f"Unexpected government preference order: {government_tiers}")
        government_pass = provider_action(
            client, providers["Simulation Government Hospital"], government_booking, "pass"
        )
        require(government_pass.status_code == 200, f"English webhook pass failed: {government_pass.get_data(as_text=True)}")
        require(government_pass.get_json().get("next_hospital") == "Simulation Affordable Hospital", "Government preference did not advance to the next ranked facility")
        print("[PASS] English-language webhook and explicit government preference")

        default_id = f"sim-default-{uuid4()}"
        default_booking = submit_webhook(
            client,
            call_id=default_id,
            preferred_tier=None,
            language="hi",
            pool_number=2,
        )
        default_tiers = ordered_candidate_tiers(app, default_booking)
        require(default_tiers == ["affordable", "government", "private"], f"Unexpected default fallback order: {default_tiers}")
        print("[PASS] None preference uses affordable -> government -> private")
        print("[PASS] Replaying the default call_id creates one call and one booking")

        transitions = [
            ("Simulation Affordable Hospital", "Simulation Government Hospital"),
            ("Simulation Government Hospital", "Simulation Private Hospital"),
        ]
        for current_name, next_name in transitions:
            response = provider_action(
                client, providers[current_name], default_booking, "pass"
            )
            require(response.status_code == 200, f"Reject & Pass from {current_name} failed: {response.get_data(as_text=True)}")
            require(response.get_json().get("next_hospital") == next_name, f"Expected escalation to {next_name}, got {response.get_json()}")
            print(f"[PASS] Reject & Pass escalates {current_name.removeprefix('Simulation ')} -> {next_name.removeprefix('Simulation ')}")

        claim = provider_action(
            client, providers["Simulation Private Hospital"], default_booking, "claim"
        )
        require(claim.status_code == 200 and claim.get_json().get("status") == "claimed", "Final hospital could not claim the escalated booking")
        print("[PASS] Final ranked hospital claims the booking")
    finally:
        database_path.unlink(missing_ok=True)
        database_path.with_name(database_path.name + "-journal").unlink(missing_ok=True)


def main() -> int:
    try:
        simulate()
    except Exception as error:
        print(f"[FAIL] {error}", file=sys.stderr)
        return 1
    print("PASS: Gnani call flow simulation completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
