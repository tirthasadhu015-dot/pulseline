"""Admin provider verification and tier audit portal."""

import hmac

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from db.connection import get_db
from security import csrf_token, validate_csrf

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
VALID_TIERS = {"affordable", "government", "private"}


@admin_bp.app_context_processor
def inject_csrf_token():
    return {"csrf_token": csrf_token}


def _is_admin() -> bool:
    return session.get("account_type") == "admin"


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
            session.clear()
            session["_csrf_token"] = csrf_token()
            session["account_type"] = "admin"
            session["admin_username"] = configured_username
            return redirect(url_for("admin.providers"))
        flash("Admin credentials are invalid or not configured.", "error")
        return render_template("admin/login.html"), 401
    return render_template("admin/login.html")


@admin_bp.get("/providers")
def providers():
    if not _is_admin():
        return redirect(url_for("admin.login"))
    records = get_db().execute(
        "SELECT * FROM providers ORDER BY verification_status, facility_name COLLATE NOCASE"
    ).fetchall()
    return render_template("admin/providers.html", providers=records)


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
    session.clear()
    flash("Admin session ended.", "success")
    return redirect(url_for("admin.login"))
