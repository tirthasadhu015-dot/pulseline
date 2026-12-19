"""Small session-backed CSRF helpers for HTML form posts."""

import hmac
import secrets

from flask import abort, session


def csrf_token() -> str:
    token = session.get("_csrf_token")
    if token is None:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf(submitted: str | None) -> None:
    expected = session.get("_csrf_token", "")
    if not submitted or not expected or not hmac.compare_digest(submitted, expected):
        abort(400, description="Invalid form token")
