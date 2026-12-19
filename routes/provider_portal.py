"""Provider booking inbox and transactional claim/pass actions."""

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from db.connection import get_db
from security import csrf_token, validate_csrf

provider_bp = Blueprint("provider_portal", __name__, url_prefix="/provider")


@provider_bp.app_context_processor
def inject_csrf_token():
    return {"csrf_token": csrf_token}


def _provider():
    if session.get("account_type") != "provider":
        return None
    return get_db().execute(
        "SELECT * FROM providers WHERE id = ?", (session.get("account_id"),)
    ).fetchone()


@provider_bp.get("/dashboard")
def dashboard():
    provider = _provider()
    if provider is None:
        return redirect(url_for("auth.login"))
    if provider["verification_status"] != "approved":
        return render_template("provider/dashboard.html", provider=provider, bookings=[])

    bookings = get_db().execute(
        """SELECT b.id, b.patient_phone, b.language, b.symptoms, b.location_text,
                  b.preferred_tier, b.created_at, h.name AS hospital_name,
                  h.tier AS hospital_tier, bc.position
           FROM providers p
           JOIN hospitals h ON (h.provider_id = p.id OR
                               (h.provider_id IS NULL AND lower(trim(h.name)) = lower(trim(p.facility_name))))
           JOIN booking_candidates bc ON bc.hospital_id = h.id AND bc.status = 'offered'
           JOIN bookings b ON b.id = bc.booking_id AND b.status = 'offered'
           WHERE p.id = ? AND h.is_active = 1
           ORDER BY b.created_at, b.id""",
        (provider["id"],),
    ).fetchall()
    return render_template("provider/dashboard.html", provider=provider, bookings=bookings)


def _authorized_provider():
    provider = _provider()
    if provider is None:
        return None, (jsonify(error="provider login required"), 401)
    if provider["verification_status"] != "approved":
        return None, (jsonify(error="provider is not approved"), 403)
    return provider, None


def _validate_api_csrf():
    validate_csrf(request.headers.get("X-CSRF-Token") or request.form.get("csrf_token"))


def _current_offer(db, provider_id: int, booking_id: int):
    return db.execute(
        """SELECT bc.booking_id, bc.hospital_id, bc.position, h.name AS hospital_name
           FROM providers p
           JOIN hospitals h ON (h.provider_id = p.id OR
                               (h.provider_id IS NULL AND lower(trim(h.name)) = lower(trim(p.facility_name))))
           JOIN booking_candidates bc ON bc.hospital_id = h.id
           JOIN bookings b ON b.id = bc.booking_id
           WHERE p.id = ? AND b.id = ? AND b.status = 'offered'
             AND b.active_hospital_id = h.id AND bc.status = 'offered' AND h.is_active = 1
           LIMIT 1""",
        (provider_id, booking_id),
    ).fetchone()


@provider_bp.post("/api/bookings/<int:booking_id>/claim")
def claim_booking(booking_id: int):
    provider, error = _authorized_provider()
    if error:
        return error
    _validate_api_csrf()
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    offer = _current_offer(db, provider["id"], booking_id)
    if offer is None:
        db.rollback()
        return jsonify(error="booking is not currently offered to this facility"), 404
    db.execute(
        "UPDATE booking_candidates SET status = 'claimed' WHERE booking_id = ? AND hospital_id = ? AND status = 'offered'",
        (booking_id, offer["hospital_id"]),
    )
    db.execute(
        "UPDATE bookings SET status = 'claimed', updated_at = CURRENT_TIMESTAMP WHERE id = ? AND status = 'offered'",
        (booking_id,),
    )
    db.commit()
    return jsonify(booking_id=booking_id, status="claimed", hospital=offer["hospital_name"])


@provider_bp.post("/api/bookings/<int:booking_id>/pass")
def pass_booking(booking_id: int):
    provider, error = _authorized_provider()
    if error:
        return error
    _validate_api_csrf()
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    offer = _current_offer(db, provider["id"], booking_id)
    if offer is None:
        db.rollback()
        return jsonify(error="booking is not currently offered to this facility"), 404

    db.execute(
        "UPDATE booking_candidates SET status = 'passed' WHERE booking_id = ? AND hospital_id = ? AND status = 'offered'",
        (booking_id, offer["hospital_id"]),
    )
    next_candidate = db.execute(
        """SELECT bc.hospital_id, h.name, bc.position
           FROM booking_candidates bc JOIN hospitals h ON h.id = bc.hospital_id
           WHERE bc.booking_id = ? AND bc.position > ? AND bc.status = 'waiting'
             AND h.is_active = 1
           ORDER BY bc.position LIMIT 1""",
        (booking_id, offer["position"]),
    ).fetchone()
    if next_candidate is None:
        db.execute(
            "UPDATE bookings SET status = 'exhausted', active_hospital_id = NULL, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (booking_id,),
        )
        db.commit()
        return jsonify(booking_id=booking_id, status="exhausted", next_hospital=None)

    db.execute(
        "UPDATE booking_candidates SET status = 'offered' WHERE booking_id = ? AND hospital_id = ? AND status = 'waiting'",
        (booking_id, next_candidate["hospital_id"]),
    )
    db.execute(
        "UPDATE bookings SET status = 'offered', active_hospital_id = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (next_candidate["hospital_id"], booking_id),
    )
    db.commit()
    return jsonify(
        booking_id=booking_id,
        status="offered",
        next_hospital=next_candidate["name"],
    )
