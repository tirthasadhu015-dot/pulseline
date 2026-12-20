"""HTTP endpoint for Gnani call completion webhooks."""

import hmac
import base64
import hashlib
from pathlib import Path
from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, jsonify, request

from ..db.connection import get_db
from ..services.gnani_webhook import process_gnani_call
from ..services.voice_audio import VoiceAudioError, get_or_create_readout

webhooks_bp = Blueprint("webhooks", __name__, url_prefix="/webhooks")


def _gnani_webhook_authorized() -> bool:
    secret = str(current_app.config.get("GNANI_WEBHOOK_SECRET", "") or "")
    if not secret:
        return bool(
            current_app.config.get("GNANI_WEBHOOK_DEV_BYPASS")
            and (current_app.testing or current_app.debug or current_app.config.get("DEMO_MODE"))
        )
    authorization = request.headers.get("Authorization", "")
    bearer = authorization[7:] if authorization.startswith("Bearer ") else ""
    token = request.headers.get("X-Webhook-Token", "")
    signature = request.headers.get("X-Gnani-Signature", "")
    expected_signature = "sha256=" + hmac.new(secret.encode(), request.get_data(cache=True), hashlib.sha256).hexdigest()
    return any((
        bearer and hmac.compare_digest(bearer, secret),
        token and hmac.compare_digest(token, secret),
        signature and hmac.compare_digest(signature, expected_signature),
    ))


def _map_gnani_payload(payload: dict) -> dict:
    mapped = dict(payload)
    def first(*keys, default=None):
        return next((mapped[key] for key in keys if mapped.get(key) not in (None, "")), default)

    call_id = first("call_id", "call_sid", "session_id", "event_id", "id")
    if call_id is not None:
        mapped["call_id"] = call_id
    mapped["patient_phone"] = first("patient_phone", "caller_phone", "caller_number", "phone_number")
    mapped["language"] = str(first("language", "lang", default="en")).strip().lower()
    mapped["location_text"] = first("location_text", "district", "city", "area", default="")
    mapped["preferred_tier"] = first("preferred_tier", "hospital_preference", "facility_preference")
    mapped["symptoms"] = first("symptoms", "symptom", "transcript", "transcription", default="")
    state = str(first("event_type", "call_status", "status", default="")).strip().lower().replace("-", "_")
    incomplete_flag = mapped.get("incomplete")
    incomplete_flag = incomplete_flag is True or (isinstance(incomplete_flag, str) and incomplete_flag.strip().lower() in {"1", "true", "yes"})
    incomplete = state in {"disconnected", "call_disconnected", "incomplete", "intake_incomplete", "no_answer", "failed"} or incomplete_flag
    confirmed = first("seat_confirmed", "booking_confirmed", default=None)
    if confirmed is None:
        confirmed = "yes" if incomplete or state in {"completed", "complete", "confirmed", "booking_created"} else "no"
    elif isinstance(confirmed, bool):
        confirmed = "yes" if confirmed else "no"
    mapped["seat_confirmed"] = str(confirmed).strip().lower()
    mapped["channel"] = "voice"
    if incomplete and mapped["seat_confirmed"] == "yes":
        mapped["request_status"] = "pending_claim"
        mapped.setdefault("expires_at", (datetime.now(timezone.utc) + timedelta(minutes=10)).replace(microsecond=0).isoformat().replace("+00:00", "Z"))
    return mapped


def _elevenlabs_webhook_authorized() -> bool:
    configured_secret = current_app.config.get("ELEVENLABS_WEBHOOK_SECRET", "")
    if not configured_secret:
        return False
    supplied = request.headers.get("Authorization", "")
    if supplied.startswith("Bearer "):
        supplied = supplied[7:]
    else:
        supplied = request.headers.get("X-Webhook-Token", "")
    return hmac.compare_digest(supplied, configured_secret)


@webhooks_bp.post("/gnani-call")
@webhooks_bp.post("/gnani/call-status")
def gnani_call():
    if not _gnani_webhook_authorized():
        configured = bool(current_app.config.get("GNANI_WEBHOOK_SECRET", ""))
        return jsonify(error="unauthorized" if configured else "webhook authentication is not configured"), 401 if configured else 503

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="request body must be a JSON object"), 400
    try:
        call_payload = _map_gnani_payload(payload)
        db = get_db()
        result = process_gnani_call(db, call_payload)
    except ValueError as error:
        return jsonify(error=str(error)), 400

    # Booking persistence commits inside process_gnani_call before any TTS network call.
    if result.get("duplicate"):
        return jsonify({**result, "voice_reply": None, "tts_status": "duplicate_skipped"}), 200

    language = str(call_payload.get("language", "en")).strip().lower()
    replies = {
        "en": (
            "Your health request has been sent to a nearby care provider. "
            "A representative will contact you soon."
            if result.get("booking_id")
            else "Thank you for calling PulseLine. No booking request was created. Goodbye."
        ),
        "bn": (
            "আপনার স্বাস্থ্য অনুরোধটি কাছের সেবাকেন্দ্রে পাঠানো হয়েছে। একজন প্রতিনিধি শীঘ্রই যোগাযোগ করবেন।"
            if result.get("booking_id")
            else "PulseLine-এ ফোন করার জন্য ধন্যবাদ। কোনো বুকিং অনুরোধ তৈরি হয়নি। বিদায়।"
        ),
        "hi": (
            "आपका स्वास्थ्य अनुरोध पास के सेवा केंद्र को भेज दिया गया है। एक प्रतिनिधि जल्द संपर्क करेगा।"
            if result.get("booking_id")
            else "PulseLine पर कॉल करने के लिए धन्यवाद। कोई बुकिंग अनुरोध नहीं बना। नमस्कार।"
        ),
    }
    if language not in replies:
        language = "en"
    reply_text = replies[language]
    api_key = current_app.config.get("ELEVENLABS_API_KEY", "")
    voice_id = current_app.config.get("ELEVENLABS_VOICE_ID", "")
    voice_provider = "elevenlabs" if api_key and voice_id else "text_fallback"
    tts_status = "fallback"
    audio_cache_hit = False
    audio_base64 = None
    tts_fallback_reason = "missing_credentials" if not (api_key and voice_id) else None
    tts_message = "ElevenLabs audio is not configured; use the confirmation text." if tts_fallback_reason else None
    if api_key and voice_id:
        try:
            audio_path, created = get_or_create_readout(
                reply_text,
                language,
                api_key=api_key,
                voice_id=voice_id,
                cache_dir=Path(current_app.instance_path) / "audio_cache",
                model_id=current_app.config.get("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2"),
                output_format=current_app.config.get("ELEVENLABS_OUTPUT_FORMAT", "mp3_44100_128"),
                timeout_seconds=1.5,
                retries=1,
            )
            audio_base64 = base64.b64encode(audio_path.read_bytes()).decode("ascii")
            audio_cache_hit = not created
            tts_status = "cached" if audio_cache_hit else "generated"
        except VoiceAudioError as error:
            tts_status = "fallback"
            tts_fallback_reason = error.reason
            tts_message = error.safe_message
        except Exception:
            tts_status = "fallback"
            tts_fallback_reason = "tts_unavailable"
            tts_message = "Audio is temporarily unavailable; use the confirmation text."

    try:
        db.execute(
            """UPDATE calls SET voice_provider = ?, tts_status = ?, audio_cache_hit = ?,
                      updated_at = CURRENT_TIMESTAMP WHERE call_id = ?""",
            (voice_provider, tts_status, int(audio_cache_hit), result["call_id"]),
        )
        db.commit()
    except Exception:
        db.rollback()

    result.update(
        voice_reply=reply_text,
        voice_provider=voice_provider,
        tts_status=tts_status,
        audio_cache_hit=audio_cache_hit,
        audio_base64=audio_base64,
        tts_fallback_reason=tts_fallback_reason,
        tts_message=tts_message,
    )
    return jsonify(result), 200


@webhooks_bp.post("/elevenlabs/call-status")
def elevenlabs_call_status():
    if not _elevenlabs_webhook_authorized():
        configured = bool(current_app.config.get("ELEVENLABS_WEBHOOK_SECRET", ""))
        return jsonify(error="unauthorized" if configured else "webhook authentication is not configured"), 401 if configured else 503

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="request body must be a JSON object"), 400
    raw_type = payload.get("event_type", payload.get("status", ""))
    if not isinstance(raw_type, str):
        return jsonify(error="event_type must be text"), 400
    event_type = raw_type.strip().lower().replace("-", "_")
    allowed_events = {"call_disconnected", "disconnected", "incomplete", "intake_incomplete", "no_answer"}
    if event_type not in allowed_events:
        return jsonify(error="unsupported call status event"), 400
    call_sid = payload.get("call_sid", payload.get("call_id", ""))
    event_id = payload.get("event_id", payload.get("id", ""))
    if not isinstance(call_sid, str):
        return jsonify(error="call_sid must be text"), 400
    if not isinstance(event_id, str):
        return jsonify(error="event_id must be text"), 400
    call_sid = call_sid.strip()
    event_id = event_id.strip() or f"{call_sid}:{event_type}"
    call_sid = call_sid or event_id
    if not call_sid or len(call_sid) > 160 or not event_id or len(event_id) > 200:
        return jsonify(error="call_sid or event_id is invalid"), 400

    patient_phone = payload.get("patient_phone")
    if not isinstance(patient_phone, str) or sum(char.isdigit() for char in patient_phone) < 7:
        return jsonify(error="patient_phone with at least 7 digits is required"), 400

    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute(
            """INSERT OR IGNORE INTO voice_handoff_events
               (event_id, call_sid, event_type, processing_status, callback_summary)
               VALUES (?, ?, ?, 'received', ?)""",
            (event_id, call_sid, event_type, "Call disconnected or intake incomplete; request queued for provider review."),
        )
        event = db.execute(
            "SELECT event_id, call_sid, event_type, booking_id, processing_status FROM voice_handoff_events WHERE event_id = ?",
            (event_id,),
        ).fetchone()
        db.commit()
    except Exception:
        db.rollback()
        raise
    if event["call_sid"] != call_sid or event["event_type"] != event_type:
        return jsonify(error="event_id is already associated with a different call event"), 409
    if event["processing_status"] == "processed":
        return jsonify(event_id=event_id, call_sid=call_sid, booking_id=event["booking_id"],
                       duplicate=True, status="under_review"), 200

    existing_call = db.execute("SELECT 1 FROM calls WHERE call_id = ?", (call_sid,)).fetchone()
    call_id = call_sid
    if existing_call:
        existing_booking = db.execute("SELECT id FROM bookings WHERE call_id = ?", (call_sid,)).fetchone()
        if existing_booking is None:
            call_id = f"handoff-{hashlib.sha256(call_sid.encode('utf-8')).hexdigest()[:40]}"
    language = payload.get("language", "en")
    location_text = payload.get("location_text", "")
    if not isinstance(location_text, str):
        location_text = ""
    preferred_tier = payload.get("preferred_tier")
    if preferred_tier is not None and not isinstance(preferred_tier, str):
        return jsonify(error="preferred_tier must be text"), 400
    handoff_payload = {
        "call_id": call_id,
        "channel": "voice",
        "patient_phone": patient_phone,
        "from_number": payload.get("from_number", ""),
        "seat_confirmed": "yes",
        "language": language,
        "patient_name": payload.get("patient_name", ""),
        "symptoms": payload.get("symptoms", ""),
        "location_text": location_text,
        "preferred_tier": preferred_tier,
        "request_status": "pending_claim",
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }
    try:
        result = process_gnani_call(db, handoff_payload)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    booking_id = result.get("booking_id")
    if booking_id is None:
        return jsonify(error="call status could not be added to the booking queue"), 409
    db.execute(
        """UPDATE bookings SET request_status = 'pending_claim'
           WHERE id = ? AND status = 'offered' AND request_status IS NULL""",
        (booking_id,),
    )
    db.execute(
        """UPDATE voice_handoff_events SET booking_id = ?, processing_status = 'processed',
                  updated_at = CURRENT_TIMESTAMP WHERE event_id = ?""",
        (booking_id, event_id),
    )
    db.commit()
    return jsonify(
        event_id=event_id,
        call_sid=call_sid,
        booking_id=booking_id,
        duplicate=bool(result.get("duplicate")),
        status="under_review",
        callback_summary="Call follow-up request queued for facility review.",
    ), 200
