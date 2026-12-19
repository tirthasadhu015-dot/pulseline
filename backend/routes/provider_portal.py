"""Provider booking inbox and transactional claim/pass actions."""

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for

from ..db.connection import get_db
from ..security import csrf_token, validate_csrf
from ..services.demo_mode import create_demo_booking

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
        return render_template(
            "provider/dashboard.html",
            provider=provider,
            bookings=[],
            demo_mode=current_app.config.get("DEMO_MODE", False),
        )

    bookings = get_db().execute(
        """SELECT b.id, b.channel, b.patient_phone, b.language, b.symptoms, b.location_text,
                  b.preferred_tier, b.created_at, h.name AS hospital_name,
                  h.tier AS hospital_tier, bc.position,
                  CASE WHEN bc.completed_at IS NOT NULL THEN 'completed'
                       WHEN bc.status = 'offered' THEN 'pending_claim'
                       ELSE bc.status END AS display_status
           FROM providers p
           JOIN hospitals h ON (h.provider_id = p.id OR
                               (h.provider_id IS NULL AND lower(trim(h.name)) = lower(trim(p.facility_name))))
           JOIN booking_candidates bc ON bc.hospital_id = h.id
                AND bc.status IN ('offered', 'claimed', 'passed')
           JOIN bookings b ON b.id = bc.booking_id
           WHERE p.id = ? AND h.is_active = 1
           ORDER BY CASE WHEN bc.completed_at IS NULL THEN 0 ELSE 1 END,
                    b.created_at DESC, b.id DESC""",
        (provider["id"],),
    ).fetchall()
    return render_template(
        "provider/dashboard.html",
        provider=provider,
        bookings=bookings,
        demo_mode=current_app.config.get("DEMO_MODE", False),
    )


def _authorized_provider():
    provider = _provider()
    if provider is None:
        return None, (jsonify(error="provider login required"), 401)
    if provider["verification_status"] != "approved":
        return None, (jsonify(error="provider is not approved"), 403)
    return provider, None


def _validate_api_csrf():
    validate_csrf(request.headers.get("X-CSRF-Token") or request.form.get("csrf_token"))


@provider_bp.post("/api/demo/pending-claim")
def create_demo_pending_claim():
    if not current_app.config.get("DEMO_MODE", False):
        return jsonify(error="Demo Mode is disabled"), 403
    provider, error = _authorized_provider()
    if error:
        return error
    _validate_api_csrf()
    payload = request.get_json(silent=True) if request.is_json else request.form
    language = payload.get("language", "bn") if payload else "bn"
    try:
        result = create_demo_booking(get_db(), provider["id"], language)
    except ValueError as error:
        return jsonify(error=str(error)), 409
    return jsonify(**result, status="pending_claim", channel="demo"), 201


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


@provider_bp.post("/api/bookings/<int:booking_id>/complete")
def complete_booking(booking_id: int):
    provider, error = _authorized_provider()
    if error:
        return error
    _validate_api_csrf()
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    current = db.execute(
        """SELECT bc.hospital_id, h.name AS hospital_name
           FROM providers p
           JOIN hospitals h ON (h.provider_id = p.id OR
                               (h.provider_id IS NULL AND lower(trim(h.name)) = lower(trim(p.facility_name))))
           JOIN booking_candidates bc ON bc.hospital_id = h.id
           JOIN bookings b ON b.id = bc.booking_id
           WHERE p.id = ? AND b.id = ? AND b.status = 'claimed'
             AND b.active_hospital_id = h.id AND bc.status = 'claimed'
             AND bc.completed_at IS NULL AND h.is_active = 1
           LIMIT 1""",
        (provider["id"], booking_id),
    ).fetchone()
    if current is None:
        db.rollback()
        return jsonify(error="booking is not currently claimed by this facility"), 404
    db.execute(
        """UPDATE booking_candidates SET completed_at = CURRENT_TIMESTAMP
           WHERE booking_id = ? AND hospital_id = ? AND status = 'claimed'
             AND completed_at IS NULL""",
        (booking_id, current["hospital_id"]),
    )
    db.commit()
    return jsonify(booking_id=booking_id, status="completed", hospital=current["hospital_name"])
