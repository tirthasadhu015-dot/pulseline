"""Registration and login routes for users and care providers."""

import re
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from db.connection import get_db
from security import csrf_token, validate_csrf

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
PROVIDER_KINDS = {"hospital", "doctor", "nursing_home"}
FACILITY_TYPES = {"government", "private"}
TIERS = {"affordable", "government", "private"}
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,40}$")


@auth_bp.app_context_processor
def inject_csrf_token():
    return {"csrf_token": csrf_token}


def _valid_password(password: str) -> bool:
    return len(password) >= 10


@auth_bp.route("/register/user", methods=["GET", "POST"])
def register_user():
    if request.method == "POST":
        validate_csrf(request.form.get("csrf_token"))
        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not name or not USERNAME_RE.fullmatch(username) or not _valid_password(password):
            flash("Enter your name, a 3–40 character username, and a password of at least 10 characters.", "error")
            return render_template("auth/register_user.html"), 400
        try:
            get_db().execute(
                "INSERT INTO users (name, username, password_hash) VALUES (?, ?, ?)",
                (name, username, generate_password_hash(password)),
            )
            get_db().commit()
        except sqlite3.IntegrityError:
            flash("That username is already in use.", "error")
            return render_template("auth/register_user.html"), 409
        flash("Account created. You can now log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register_user.html")


@auth_bp.route("/register/provider", methods=["GET", "POST"])
def register_provider():
    if request.method == "POST":
        validate_csrf(request.form.get("csrf_token"))
        facility_name = request.form.get("facility_name", "").strip()
        provider_kind = request.form.get("provider_kind", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        facility_type = request.form.get("facility_type", "").strip()
        tier = request.form.get("tier", "").strip()
        valid = (
            facility_name
            and provider_kind in PROVIDER_KINDS
            and USERNAME_RE.fullmatch(username)
            and _valid_password(password)
            and facility_type in FACILITY_TYPES
            and tier in TIERS
            and (facility_type != "government" or tier == "government")
            and (facility_type != "private" or tier in {"affordable", "private"})
        )
        if not valid:
            flash("Check the facility details, tier, username, and password requirements.", "error")
            return render_template("auth/register_provider.html", form=request.form), 400

        try:
            commission_rate = (
                0.0
                if facility_type == "government"
                else float(request.form.get("commission_rate", "1.0"))
            )
        except ValueError:
            flash("Choose a valid referral commission rate.", "error")
            return render_template("auth/register_provider.html", form=request.form), 400
        if facility_type == "private" and not 1.0 <= commission_rate <= 2.0:
            flash("Private facility referral commission must be between 1.0% and 2.0%.", "error")
            return render_template("auth/register_provider.html", form=request.form), 400
        try:
            cursor = get_db().execute(
                """INSERT INTO providers
                   (facility_name, provider_kind, username, password_hash,
                    facility_type, tier, commission_rate)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    facility_name,
                    provider_kind,
                    username,
                    generate_password_hash(password),
                    facility_type,
                    tier,
                    commission_rate,
                ),
            )
            provider_id = cursor.lastrowid
            # Attach an existing routing facility when its registered name matches.
            get_db().execute(
                """UPDATE hospitals SET provider_id = ?
                   WHERE lower(trim(name)) = lower(trim(?)) AND provider_id IS NULL""",
                (provider_id, facility_name),
            )
            get_db().execute(
                """INSERT INTO provider_audit_logs
                   (provider_id, admin_username, action, old_tier, new_tier, new_status)
                   VALUES (?, 'system', 'registered', NULL, ?, 'pending')""",
                (provider_id, tier),
            )
            get_db().commit()
        except sqlite3.IntegrityError:
            get_db().rollback()
            flash("That username is already in use or the submitted facility details are invalid.", "error")
            return render_template("auth/register_provider.html", form=request.form), 409
        flash("Provider application submitted for verification.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register_provider.html", form={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        validate_csrf(request.form.get("csrf_token"))
        account_type = request.form.get("account_type", "user")
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        table = "providers" if account_type == "provider" else "users"
        if account_type not in {"user", "provider"}:
            flash("Choose a valid account type.", "error")
            return render_template("auth/login.html"), 400
        account = get_db().execute(
            f"SELECT * FROM {table} WHERE username = ? COLLATE NOCASE", (username,)
        ).fetchone()
        if account is None or not check_password_hash(account["password_hash"], password):
            flash("Username or password is incorrect.", "error")
            return render_template("auth/login.html"), 401
        session.clear()
        session["_csrf_token"] = csrf_token()
        session["account_type"] = account_type
        session["account_id"] = account["id"]
        if account_type == "provider":
            session["verification_status"] = account["verification_status"]
            return redirect(url_for("auth.provider_dashboard"))
        return redirect(url_for("auth.user_dashboard"))
    return render_template("auth/login.html")


@auth_bp.get("/provider/dashboard")
def provider_dashboard():
    if session.get("account_type") != "provider":
        return redirect(url_for("auth.login"))
    provider = get_db().execute(
        "SELECT * FROM providers WHERE id = ?", (session["account_id"],)
    ).fetchone()
    if provider is None:
        session.clear()
        return redirect(url_for("auth.login"))
    return render_template("auth/provider_dashboard.html", provider=provider)


@auth_bp.get("/user/dashboard")
def user_dashboard():
    if session.get("account_type") != "user":
        return redirect(url_for("auth.login"))
    user = get_db().execute("SELECT * FROM users WHERE id = ?", (session["account_id"],)).fetchone()
    if user is None:
        session.clear()
        return redirect(url_for("auth.login"))
    return redirect(url_for("user_portal.portal"))


@auth_bp.post("/logout")
def logout():
    validate_csrf(request.form.get("csrf_token"))
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
