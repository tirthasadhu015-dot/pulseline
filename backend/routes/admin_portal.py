"""Admin provider verification and tier audit portal."""

import hmac

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, session, url_for

from ..db.connection import get_db
from ..security import clear_session_preserving_csrf, csrf_token, validate_csrf

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
VALID_TIERS = {"affordable", "government", "private"}


@admin_bp.app_context_processor
def inject_csrf_token():
    return {"csrf_token": csrf_token}


def _is_admin() -> bool:
    return session.get("account_type") == "admin"


def _provider_records():
    return get_db().execute(
        "SELECT * FROM providers ORDER BY verification_status, facility_name COLLATE NOCASE"
    ).fetchall()


@admin_bp.get("/")
def index():
    return redirect(url_for("admin.dashboard" if _is_admin() else "admin.login"))


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        validate_csrf(request.form.get("csrf_token"))
        configured_username = current_app.config.get("ADMIN_USERNAME", "")
        configured_password = current_app.config.get("ADMIN_PASSWORD", "")
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if (
            configured_username
            and configured_password
            and hmac.compare_digest(username, configured_username)
            and hmac.compare_digest(password, configured_password)
        ):
            clear_session_preserving_csrf()
            session["account_type"] = "admin"
            session["admin_username"] = configured_username
            return redirect(url_for("admin.dashboard"))
        flash("Admin credentials are invalid or not configured.", "error")
        return render_template("admin/login.html"), 401
    return render_template("admin/login.html")


@admin_bp.get("/dashboard")
def dashboard():
    if not _is_admin():
        return redirect(url_for("admin.login"))
    db = get_db()
    records = _provider_records()
    metrics = {
        "pending": db.execute("SELECT COUNT(*) FROM providers WHERE verification_status = 'pending'").fetchone()[0],
        "approved": db.execute("SELECT COUNT(*) FROM providers WHERE verification_status = 'approved'").fetchone()[0],
        "bookings": db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "claimed": db.execute("SELECT COUNT(*) FROM bookings WHERE status = 'claimed'").fetchone()[0],
    }
    incoming_bookings = db.execute(
        """SELECT b.id, b.patient_name, b.patient_phone, b.channel, b.language,
                  b.symptoms, b.location_text, b.request_status, b.created_at,
                  h.name AS hospital_name,
                  (SELECT e.event_type FROM voice_handoff_events e WHERE e.booking_id = b.id
                   ORDER BY e.created_at DESC LIMIT 1) AS handoff_event
           FROM bookings b LEFT JOIN hospitals h ON h.id = b.active_hospital_id
           WHERE b.status = 'offered' AND COALESCE(b.request_status, 'pending_claim')
                 IN ('pending_claim', 'passed')
             AND COALESCE(b.request_status, '') != 'expired'
           ORDER BY b.created_at DESC, b.id DESC LIMIT 25"""
    ).fetchall()
    return render_template(
        "admin/dashboard.html", providers=records, metrics=metrics,
        incoming_bookings=incoming_bookings,
    )


@admin_bp.get("/providers")
def providers():
    return dashboard()


@admin_bp.post("/providers/<int:provider_id>/status")
def update_status(provider_id: int):
    if not _is_admin():
        return redirect(url_for("admin.login"))
    validate_csrf(request.form.get("csrf_token"))
    status = request.form.get("status", "")
    if status not in {"approved", "rejected"}:
        flash("Choose approve or reject.", "error")
        return redirect(url_for("admin.providers"))
    db = get_db()
    provider = db.execute("SELECT * FROM providers WHERE id = ?", (provider_id,)).fetchone()
    if provider is None:
        flash("Provider not found.", "error")
        return redirect(url_for("admin.providers"))
    db.execute(
        "UPDATE providers SET verification_status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (status, provider_id),
    )
    db.execute(
        """INSERT INTO provider_audit_logs
           (provider_id, admin_username, action, old_tier, new_tier, old_status, new_status)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            provider_id,
            session["admin_username"],
            status,
            provider["tier"],
            provider["tier"],
            provider["verification_status"],
            status,
        ),
    )
    db.commit()
    flash(f"Provider {status}.", "success")
    return redirect(url_for("admin.providers"))


def verify_provider(provider_id: int):
    if not _is_admin():
        return jsonify(error="admin login required"), 401
    validate_csrf(request.headers.get("X-CSRF-Token") or request.form.get("csrf_token"))
    payload = request.get_json(silent=True) if request.is_json else request.form
    status = (payload.get("status", "approved") if payload else "approved")
    if not isinstance(status, str) or status not in {"approved", "rejected"}:
        return jsonify(error="status must be approved or rejected"), 400
    db = get_db()
    provider = db.execute("SELECT * FROM providers WHERE id = ?", (provider_id,)).fetchone()
    if provider is None:
        return jsonify(error="provider not found"), 404
    if provider["verification_status"] != status:
        db.execute(
            "UPDATE providers SET verification_status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (status, provider_id),
        )
        db.execute(
            """INSERT INTO provider_audit_logs
               (provider_id, admin_username, action, old_tier, new_tier, old_status, new_status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (provider_id, session["admin_username"], status, provider["tier"], provider["tier"],
             provider["verification_status"], status),
        )
        db.commit()
    return jsonify(provider_id=provider_id, status=status)


@admin_bp.post("/providers/<int:provider_id>/tier")
def update_tier(provider_id: int):
    if not _is_admin():
        return redirect(url_for("admin.login"))
    validate_csrf(request.form.get("csrf_token"))
    tier = request.form.get("tier", "")
    db = get_db()
    provider = db.execute("SELECT * FROM providers WHERE id = ?", (provider_id,)).fetchone()
    if provider is None:
        flash("Provider not found.", "error")
        return redirect(url_for("admin.providers"))
    permitted = tier in VALID_TIERS
    permitted = permitted and (
        (provider["facility_type"] == "government" and tier == "government")
        or (provider["facility_type"] == "private" and tier in {"affordable", "private"})
    )
    if not permitted:
        flash("That tier is not valid for the registered facility type.", "error")
        return redirect(url_for("admin.providers"))
    if provider["tier"] != tier:
        db.execute(
            "UPDATE providers SET tier = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (tier, provider_id),
        )
        db.execute(
            """INSERT INTO provider_audit_logs
               (provider_id, admin_username, action, old_tier, new_tier, old_status, new_status)
               VALUES (?, ?, 'tier_updated', ?, ?, ?, ?)""",
            (
                provider_id,
                session["admin_username"],
                provider["tier"],
                tier,
                provider["verification_status"],
                provider["verification_status"],
            ),
        )
        db.commit()
    flash("Provider tier reviewed.", "success")
    return redirect(url_for("admin.providers"))


@admin_bp.get("/providers/<int:provider_id>/audit")
def provider_audit(provider_id: int):
    if not _is_admin():
        return redirect(url_for("admin.login"))
    provider = get_db().execute("SELECT * FROM providers WHERE id = ?", (provider_id,)).fetchone()
    if provider is None:
        flash("Provider not found.", "error")
        return redirect(url_for("admin.providers"))
    entries = get_db().execute(
        "SELECT * FROM provider_audit_logs WHERE provider_id = ? ORDER BY created_at DESC, id DESC",
        (provider_id,),
    ).fetchall()
    return render_template("admin/audit.html", provider=provider, entries=entries)


@admin_bp.post("/logout")
def logout():
    validate_csrf(request.form.get("csrf_token"))
    clear_session_preserving_csrf()
    flash("Admin session ended.", "success")
    return redirect(url_for("admin.login"))
