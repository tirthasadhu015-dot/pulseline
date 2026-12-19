"""HTTP endpoint for Gnani call completion webhooks."""

import hmac

from flask import Blueprint, current_app, jsonify, request

from ..db.connection import get_db
from ..services.gnani_webhook import process_gnani_call

webhooks_bp = Blueprint("webhooks", __name__, url_prefix="/webhooks")


@webhooks_bp.post("/gnani-call")
def gnani_call():
    configured_secret = current_app.config.get("GNANI_WEBHOOK_SECRET", "")
    if configured_secret:
        supplied = request.headers.get("Authorization", "")
        expected = f"Bearer {configured_secret}"
        if not hmac.compare_digest(supplied, expected):
            return jsonify(error="unauthorized"), 401

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="request body must be a JSON object"), 400
    try:
        call_payload = dict(payload)
        call_payload["channel"] = "voice"
        result = process_gnani_call(get_db(), call_payload)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    return jsonify(result), 200
