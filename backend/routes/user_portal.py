"""Multilingual patient portal, call-back requests, and stage voice fallback."""

from __future__ import annotations

import json
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
from uuid import uuid4

from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for

from ..db.connection import get_db
from ..security import csrf_token, validate_csrf
from ..services.gnani_webhook import process_gnani_call
from ..services.health_requests import create_health_request, expire_pending_requests
from ..services.routing import geocode_address, rank_facilities
from ..services.voice_audio import VoiceAudioError, get_or_create_readout
from pathlib import Path

user_bp = Blueprint("user_portal", __name__, url_prefix="/user")
SUPPORTED_LANGUAGES = {"bn", "hi", "en"}
FALLBACK_LOCATION = (23.70, 87.29)

HEALTH_TEXT = {
    "en": {"title": "Send Health Request", "name": "Patient name", "phone": "Patient phone", "symptoms": "Symptoms", "city": "City or village", "tier": "Preferred facility type (optional)", "any": "No preference", "language": "Language", "submit": "Send Health Request", "intro": "Nearby facilities will review your request. Your phone number is shared with the assigned facility.", "timer": "Time remaining", "pending": "Under Review", "pending_detail": "Waiting for a nearby hospital or clinic.", "claimed": "Approved", "passed": "Rejected / Escalating", "passed_detail": "Your request moved to the next facility in the queue.", "expired": "Expired", "expired_detail": "This request timed out. You can send a new request.", "facility": "Accepting facility", "address": "Address", "retry": "Send a new request", "loading": "Checking request status…"},
    "bn": {"title": "স্বাস্থ্য অনুরোধ পাঠান", "name": "রোগীর নাম", "phone": "রোগীর ফোন নম্বর", "symptoms": "উপসর্গ", "city": "শহর বা গ্রাম", "tier": "পছন্দের প্রতিষ্ঠানের ধরন (ঐচ্ছিক)", "any": "কোনও পছন্দ নেই", "language": "ভাষা", "submit": "স্বাস্থ্য অনুরোধ পাঠান", "intro": "কাছের স্বাস্থ্যকেন্দ্র আপনার অনুরোধ দেখবে। নির্ধারিত কেন্দ্রকে আপনার ফোন নম্বর দেওয়া হবে।", "timer": "সময় বাকি", "pending": "পর্যালোচনাধীন", "pending_detail": "কাছের হাসপাতাল বা ক্লিনিকের উত্তরের অপেক্ষায়।", "claimed": "অনুমোদিত", "passed": "অন্য কেন্দ্রে পাঠানো হয়েছে", "passed_detail": "আপনার অনুরোধ সারির পরের কেন্দ্রে পাঠানো হয়েছে।", "expired": "মেয়াদ শেষ", "expired_detail": "এই অনুরোধের সময় শেষ হয়েছে। নতুন অনুরোধ পাঠাতে পারেন।", "facility": "গ্রহণকারী কেন্দ্র", "address": "ঠিকানা", "retry": "নতুন অনুরোধ পাঠান", "loading": "অনুরোধের অবস্থা দেখা হচ্ছে…"},
    "hi": {"title": "स्वास्थ्य अनुरोध भेजें", "name": "मरीज़ का नाम", "phone": "मरीज़ का फ़ोन नंबर", "symptoms": "लक्षण", "city": "शहर या गाँव", "tier": "पसंदीदा सुविधा का प्रकार (वैकल्पिक)", "any": "कोई प्राथमिकता नहीं", "language": "भाषा", "submit": "स्वास्थ्य अनुरोध भेजें", "intro": "आस-पास की सुविधाएँ आपके अनुरोध की समीक्षा करेंगी। आपका फ़ोन नंबर निर्धारित सुविधा के साथ साझा किया जाएगा।", "timer": "बाकी समय", "pending": "समीक्षा जारी", "pending_detail": "नज़दीकी अस्पताल या क्लिनिक के जवाब की प्रतीक्षा है।", "claimed": "स्वीकृत", "passed": "अस्वीकृत / आगे भेजा गया", "passed_detail": "आपका अनुरोध कतार में अगली सुविधा को भेज दिया गया है।", "expired": "समय समाप्त", "expired_detail": "इस अनुरोध का समय समाप्त हो गया। आप नया अनुरोध भेज सकते हैं।", "facility": "स्वीकार करने वाली सुविधा", "address": "पता", "retry": "नया अनुरोध भेजें", "loading": "अनुरोध की स्थिति देखी जा रही है…"},
}

TEXT = {
    "en": {
        "language": "Language",
        "title": "Find care near you",
        "search_title": "Compare nearby services",
        "location": "Your location",
        "location_placeholder": "Town, area, or address",
        "symptoms": "Symptoms or care needed",
        "symptoms_placeholder": "Describe what help you need",
        "preferred_tier": "Preferred facility type",
        "any_tier": "No preference",
        "affordable": "Affordable",
        "government": "Government",
        "private": "Private",
        "search": "Search services",
        "compare": "Service comparison",
        "facility": "Facility",
        "tier": "Routing tier",
        "distance": "Distance",
        "phone": "Phone",
        "request_callback": "Request a call back",
        "patient_phone": "Your phone number",
        "callback_button": "Request a call back",
        "helpline": "Pilot helpline",
        "helpline_caption": "No internet needed? Dial the pilot line for 3-language voice support.",
        "mapping": "This pilot number maps to a future 1800 toll-free helpline.",
        "voice_title": "Voice input for stage demos",
        "browser_voice": "Browser speech recognition",
        "llm_voice": "LLM fallback",
        "process_transcript": "Process transcript",
        "start_voice": "Start voice input",
        "transcript": "Voice transcript",
        "submit": "Send request",
        "future_tab": "Future Plan: ASHA Worker Integration",
        "future_heading": "Future Plan: ASHA Worker Integration",
        "future_intro": "Planned for a future phase, upon authorized government API access:",
        "prealerts": "Pre-alerts to ASHA workers for relevant patient referrals.",
        "followups": "Home follow-ups after a referral or care visit.",
        "referrals": "Referral tracking across facilities and follow-up outcomes.",
        "empty": "Search by location to compare available facilities.",
        "pilot_unconfigured": "Pilot number to be configured",
        "callback_success": "Your call-back request was added to the care queue.",
    },
    "bn": {
        "language": "ভাষা",
        "title": "আপনার কাছাকাছি চিকিৎসা খুঁজুন",
        "search_title": "কাছাকাছি পরিষেবা তুলনা করুন",
        "location": "আপনার অবস্থান",
        "location_placeholder": "শহর, এলাকা বা ঠিকানা",
        "symptoms": "উপসর্গ বা প্রয়োজনীয় চিকিৎসা",
        "symptoms_placeholder": "কী ধরনের সাহায্য দরকার লিখুন",
        "preferred_tier": "পছন্দের প্রতিষ্ঠানের ধরন",
        "any_tier": "কোনও পছন্দ নেই",
        "affordable": "সাশ্রয়ী",
        "government": "সরকারি",
        "private": "বেসরকারি",
        "search": "পরিষেবা খুঁজুন",
        "compare": "পরিষেবার তুলনা",
        "facility": "চিকিৎসা প্রতিষ্ঠান",
        "tier": "রাউটিং স্তর",
        "distance": "দূরত্ব",
        "phone": "ফোন",
        "request_callback": "ফোন কলের অনুরোধ",
        "patient_phone": "আপনার ফোন নম্বর",
        "callback_button": "ফোন কলের অনুরোধ করুন",
        "helpline": "পাইলট হেল্পলাইন",
        "helpline_caption": "ইন্টারনেট নেই? তিন ভাষার ভয়েস সহায়তার জন্য পাইলট নম্বরে কল করুন।",
        "mapping": "এই পাইলট নম্বরটি ভবিষ্যতের ১৮০০ টোল-ফ্রি হেল্পলাইনে যুক্ত হবে।",
        "voice_title": "ডেমোর জন্য ভয়েস ইনপুট",
        "browser_voice": "ব্রাউজার স্পিচ রিকগনিশন",
        "llm_voice": "এলএলএম বিকল্প",
        "process_transcript": "ট্রান্সক্রিপ্ট প্রক্রিয়া করুন",
        "start_voice": "ভয়েস ইনপুট শুরু করুন",
        "transcript": "ভয়েস ট্রান্সক্রিপ্ট",
        "submit": "অনুরোধ পাঠান",
        "future_tab": "ভবিষ্যৎ পরিকল্পনা: আশা কর্মী সংযুক্তি",
        "future_heading": "ভবিষ্যৎ পরিকল্পনা: আশা কর্মী সংযুক্তি",
        "future_intro": "সরকারি API ব্যবহারের অনুমতি পাওয়ার পর ভবিষ্যৎ পর্যায়ে পরিকল্পিত:",
        "prealerts": "প্রাসঙ্গিক রোগী রেফারেলের জন্য আশা কর্মীদের আগাম সতর্কবার্তা।",
        "followups": "রেফারেল বা চিকিৎসার পর বাড়িতে ফলো-আপ।",
        "referrals": "প্রতিষ্ঠান ও ফলো-আপের ফলাফলের মধ্যে রেফারেল ট্র্যাকিং।",
        "empty": "প্রতিষ্ঠান তুলনা করতে অবস্থান দিয়ে খুঁজুন।",
        "pilot_unconfigured": "পাইলট নম্বর সেট করা হয়নি",
        "callback_success": "আপনার কল-ব্যাক অনুরোধটি কেয়ার কিউতে যোগ হয়েছে।",
    },
    "hi": {
        "language": "भाषा",
        "title": "अपने पास देखभाल खोजें",
        "search_title": "पास की सेवाओं की तुलना करें",
        "location": "आपका स्थान",
        "location_placeholder": "शहर, इलाका या पता",
        "symptoms": "लक्षण या आवश्यक देखभाल",
        "symptoms_placeholder": "बताएं कि आपको किस सहायता की ज़रूरत है",
        "preferred_tier": "पसंदीदा सुविधा प्रकार",
        "any_tier": "कोई पसंद नहीं",
        "affordable": "किफ़ायती",
        "government": "सरकारी",
        "private": "निजी",
        "search": "सेवाएं खोजें",
        "compare": "सेवा तुलना",
        "facility": "स्वास्थ्य सुविधा",
        "tier": "रूटिंग श्रेणी",
        "distance": "दूरी",
        "phone": "फ़ोन",
        "request_callback": "वापसी कॉल का अनुरोध",
        "patient_phone": "आपका फ़ोन नंबर",
        "callback_button": "वापसी कॉल का अनुरोध करें",
        "helpline": "पायलट हेल्पलाइन",
        "helpline_caption": "इंटरनेट नहीं है? तीन भाषाओं में आवाज़ सहायता के लिए पायलट नंबर पर कॉल करें।",
        "mapping": "यह पायलट नंबर भविष्य की 1800 टोल-फ़्री हेल्पलाइन से जोड़ा जाएगा।",
        "voice_title": "डेमो के लिए आवाज़ इनपुट",
        "browser_voice": "ब्राउज़र स्पीच रिकग्निशन",
        "llm_voice": "एलएलएम विकल्प",
        "process_transcript": "ट्रांसक्रिप्ट संसाधित करें",
        "start_voice": "आवाज़ इनपुट शुरू करें",
        "transcript": "आवाज़ ट्रांसक्रिप्ट",
        "submit": "अनुरोध भेजें",
        "future_tab": "भविष्य योजना: आशा कार्यकर्ता एकीकरण",
        "future_heading": "भविष्य योजना: आशा कार्यकर्ता एकीकरण",
        "future_intro": "सरकारी API की अनुमति मिलने के बाद भविष्य के चरण में प्रस्तावित:",
        "prealerts": "प्रासंगिक रोगी रेफ़रल के लिए आशा कार्यकर्ताओं को पूर्व-सूचनाएं।",
        "followups": "रेफ़रल या देखभाल के बाद घर पर फ़ॉलो-अप।",
        "referrals": "सुविधाओं और फ़ॉलो-अप परिणामों के बीच रेफ़रल ट्रैकिंग।",
        "empty": "सुविधाओं की तुलना के लिए स्थान से खोजें।",
        "pilot_unconfigured": "पायलट नंबर सेट होना बाकी है",
        "callback_success": "आपका वापसी कॉल अनुरोध देखभाल क्यू में जोड़ दिया गया है।",
    },
}


@user_bp.app_context_processor
def inject_csrf_token():
    return {"csrf_token": csrf_token}


@user_bp.post("/language")
def set_language():
    validate_csrf(request.form.get("csrf_token"))
    language = request.form.get("language", "en").lower()
    if language not in SUPPORTED_LANGUAGES:
        language = "en"
    session["ui_language"] = language
    destination = request.form.get("next", "")
    parsed = urlparse(destination)
    if not destination.startswith("/") or destination.startswith("//") or parsed.netloc:
        destination = url_for("user_portal.portal", lang=language)
    return redirect(destination)


def _current_language() -> str:
    requested = request.args.get("lang", "").lower()
    if requested in SUPPORTED_LANGUAGES:
        session["ui_language"] = requested
    stored = session.get("ui_language", "en")
    return stored if stored in SUPPORTED_LANGUAGES else "en"


@user_bp.get("/portal")
def portal():
    language = _current_language()
    location = request.args.get("location", "").strip()[:500]
    symptoms = request.args.get("symptoms", "").strip()[:1000]
    preference = request.args.get("preferred_tier", "").strip().lower() or None
    if preference not in {None, "affordable", "government", "private"}:
        preference = None

    ranked = []
    if location:
        origin = geocode_address(location, FALLBACK_LOCATION)
        hospitals = [
            dict(row)
            for row in get_db().execute(
                "SELECT * FROM hospitals WHERE is_active = 1"
            ).fetchall()
        ]
        ranked = rank_facilities(hospitals, origin, preference)[:10]
    return render_template(
        "user/portal.html",
        language=language,
        text=TEXT[language],
        location=location,
        symptoms=symptoms,
        preferred_tier=preference or "",
        facilities=ranked,
        pilot_helpline=current_app.config.get("PILOT_HELPLINE", ""),
        health_text=HEALTH_TEXT[language],
    )


def create_health_request_route():
    validate_csrf(request.headers.get("X-CSRF-Token") or request.form.get("csrf_token"))
    payload = request.get_json(silent=True) if request.is_json else request.form
    if payload is None:
        return jsonify(error="request body must be JSON or form data"), 400
    try:
        result = create_health_request(get_db(), payload)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    destination = url_for("health_request_page", request_id=result["booking_id"])
    owned_ids = session.get("health_request_ids", [])
    if not isinstance(owned_ids, list):
        owned_ids = []
    session["health_request_ids"] = (owned_ids + [result["booking_id"]])[-50:]
    if request.is_json or request.accept_mimetypes.best == "application/json":
        return jsonify(**result, redirect_url=destination, expires_in=600), 201
    return redirect(destination, code=303)


@user_bp.get("/api/voice/tts")
def booking_voice_readout():
    booking_id = request.args.get("booking_id", type=int)
    language = request.args.get("lang", "", type=str).strip().lower()
    if not booking_id or language not in SUPPORTED_LANGUAGES:
        return jsonify(available=False, fallback="browser_speech", error="invalid request"), 400

    booking = get_db().execute(
        """SELECT b.id, b.language, b.patient_name, b.location_text, b.request_status,
                  b.status, h.name AS hospital_name, h.address AS hospital_address,
                  h.tier AS hospital_tier
           FROM bookings b LEFT JOIN hospitals h ON h.id = b.active_hospital_id
           WHERE b.id = ? AND b.channel = 'web_direct'""",
        (booking_id,),
    ).fetchone()
    if booking is None:
        return jsonify(available=False, fallback="browser_speech", error="request not found"), 404

    owned_ids = session.get("health_request_ids", [])
    owns_request = isinstance(owned_ids, list) and booking_id in owned_ids
    provider_owns_offer = False
    if session.get("account_type") == "provider":
        provider = get_db().execute(
            "SELECT id, verification_status FROM providers WHERE id = ?",
            (session.get("account_id"),),
        ).fetchone()
        if provider and provider["verification_status"] == "approved":
            provider_owns_offer = get_db().execute(
                """SELECT 1 FROM booking_candidates bc JOIN hospitals h ON h.id = bc.hospital_id
                   WHERE bc.booking_id = ? AND h.is_active = 1
                     AND (h.provider_id = ? OR (h.provider_id IS NULL AND
                          lower(trim(h.name)) = lower(trim((SELECT facility_name FROM providers WHERE id = ?)))))
                     AND (bc.status IN ('offered', 'claimed') OR bc.completed_at IS NOT NULL)
                   LIMIT 1""",
                (booking_id, provider["id"], provider["id"]),
            ).fetchone() is not None
    if not owns_request and not provider_owns_offer:
        return jsonify(available=False, fallback="browser_speech", error="not authorized"), 403

    effective_language = language
    status = booking["request_status"] or "pending_claim"
    localized = {
        "en": {"pending_claim": "Under review. Your request is waiting for a nearby facility.", "claimed": "Approved by", "passed": "Your request was passed to the next facility.", "expired": "This request has expired.", "completed": "The request is complete."},
        "bn": {"pending_claim": "আপনার অনুরোধ পর্যালোচনাধীন। কাছের স্বাস্থ্যকেন্দ্রের উত্তরের অপেক্ষায় আছে।", "claimed": "আপনার অনুরোধ গ্রহণ করেছে", "passed": "আপনার অনুরোধটি পরের স্বাস্থ্যকেন্দ্রে পাঠানো হয়েছে।", "expired": "এই অনুরোধের সময় শেষ হয়েছে।", "completed": "আপনার অনুরোধটি সম্পন্ন হয়েছে।"},
        "hi": {"pending_claim": "आपका अनुरोध समीक्षा में है। पास के स्वास्थ्य केंद्र के जवाब की प्रतीक्षा है।", "claimed": "आपका अनुरोध स्वीकार किया है", "passed": "आपका अनुरोध अगले स्वास्थ्य केंद्र को भेजा गया है।", "expired": "इस अनुरोध का समय समाप्त हो गया है।", "completed": "आपका अनुरोध पूरा हो गया है।"},
    }
    parts = [f"Booking {booking_id}."]
    message = localized[effective_language].get(status, localized[effective_language]["pending_claim"])
    if status in {"claimed", "completed"} and booking["hospital_name"]:
        parts.extend([message, booking["hospital_name"]])
        if booking["hospital_address"]:
            parts.append(booking["hospital_address"])
    else:
        parts.append(message)
    readout_text = " ".join(parts)

    api_key = current_app.config.get("ELEVENLABS_API_KEY", "")
    voice_id = current_app.config.get("ELEVENLABS_VOICE_ID", "")
    if not api_key or not voice_id:
        return jsonify(
            available=False, fallback="browser_speech", fallback_reason="missing_credentials",
            message="ElevenLabs audio is not configured. Use device speech or read the text below.",
            text=readout_text,
        ), 200
    try:
        audio_path, _created = get_or_create_readout(
            readout_text,
            effective_language,
            api_key=api_key,
            voice_id=voice_id,
            cache_dir=Path(current_app.instance_path) / "audio_cache",
            model_id=current_app.config.get("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2"),
            output_format=current_app.config.get("ELEVENLABS_OUTPUT_FORMAT", "mp3_44100_128"),
        )
    except VoiceAudioError as error:
        return jsonify(
            available=False, fallback="browser_speech", fallback_reason=error.reason,
            message=error.safe_message, text=readout_text,
        ), 200
    except Exception:
        return jsonify(
            available=False, fallback="browser_speech", fallback_reason="tts_unavailable",
            message="Audio could not be prepared. Use device speech or read the text below.",
            text=readout_text,
        ), 200
    return current_app.response_class(
        audio_path.read_bytes(), mimetype="audio/mpeg",
        headers={
            "Cache-Control": "private, max-age=3600",
            "X-Readout-Text": quote(readout_text, safe=""),
        },
    )


def health_request_page(request_id: int):
    db = get_db()
    expire_pending_requests(db)
    db.commit()
    booking = db.execute(
        """SELECT id, language, patient_name, symptoms, location_text, preferred_tier,
                  expires_at, request_status
           FROM bookings WHERE id = ? AND channel = 'web_direct'""",
        (request_id,),
    ).fetchone()
    if booking is None:
        return "Health request not found", 404
    language = booking["language"] if booking["language"] in SUPPORTED_LANGUAGES else "en"
    return render_template(
        "user/request_status.html",
        booking=booking,
        language=language,
        text=HEALTH_TEXT[language],
        server_now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
    )


def health_request_status(request_id: int):
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    expire_pending_requests(db)
    booking = db.execute(
        """SELECT b.id, b.request_status, b.expires_at, b.language, b.patient_name,
                  b.location_text, h.name AS hospital_name, h.tier AS hospital_tier,
                  h.address AS hospital_address
           FROM bookings b LEFT JOIN hospitals h ON h.id = b.active_hospital_id
           WHERE b.id = ? AND b.channel = 'web_direct'""",
        (request_id,),
    ).fetchone()
    db.commit()
    if booking is None:
        return jsonify(error="health request not found"), 404
    status = booking["request_status"] or "pending_claim"
    if status == "completed":
        status = "claimed"
    return jsonify(
        request_id=booking["id"], status=status, expires_at=booking["expires_at"],
        language=booking["language"], hospital_name=booking["hospital_name"],
        hospital_tier=booking["hospital_tier"], hospital_address=booking["hospital_address"],
        server_now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
    )


@user_bp.post("/api/call-request")
def call_request():
    validate_csrf(request.headers.get("X-CSRF-Token") or request.form.get("csrf_token"))
    payload = request.get_json(silent=True) if request.is_json else request.form
    if payload is None:
        return jsonify(error="request body must be JSON or form data"), 400
    language = str(payload.get("language", "en")).lower()
    if language not in SUPPORTED_LANGUAGES:
        return jsonify(error="language must be bn, hi, or en"), 400
    call_id = str(payload.get("call_id") or uuid4())
    webhook_payload = {
        "call_id": call_id,
        "channel": "web",
        "patient_phone": payload.get("patient_phone", ""),
        "from_number": "",
        "seat_confirmed": "yes",
        "language": language,
        "symptoms": payload.get("symptoms", ""),
        "location_text": payload.get("location_text", ""),
        "preferred_tier": payload.get("preferred_tier") or None,
    }
    try:
        result = process_gnani_call(get_db(), webhook_payload)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    result["message"] = TEXT[language]["callback_success"]
    return jsonify(result), 200 if result["duplicate"] else 201


@user_bp.post("/api/voice-assist")
def voice_assist():
    validate_csrf(request.headers.get("X-CSRF-Token") or request.form.get("csrf_token"))
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="request body must be a JSON object"), 400
    transcript = payload.get("transcript", "")
    language = payload.get("language", "en")
    if not isinstance(transcript, str) or not transcript.strip() or len(transcript) > 4000:
        return jsonify(error="transcript is required and must be at most 4000 characters"), 400
    if language not in SUPPORTED_LANGUAGES:
        return jsonify(error="language must be bn, hi, or en"), 400

    endpoint = current_app.config.get("LLM_FALLBACK_URL", "").strip()
    if not endpoint:
        return jsonify(error="LLM fallback is not configured; enter the details manually."), 503
    parsed = urlparse(endpoint)
    if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1"}:
        return jsonify(error="LLM fallback endpoint must use HTTPS."), 503

    request_body = json.dumps(
        {
            "task": "Extract care request fields. Return JSON with symptoms, location_text, and preferred_tier (affordable, government, private, or null). Do not diagnose.",
            "transcript": transcript.strip(),
            "language": language,
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    api_key = current_app.config.get("LLM_FALLBACK_API_KEY", "")
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    outbound = Request(endpoint, data=request_body, headers=headers, method="POST")
    try:
        with urlopen(outbound, timeout=8) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
        return jsonify(error="LLM fallback is unavailable; enter the details manually."), 502
    if not isinstance(result, dict):
        return jsonify(error="LLM fallback returned an invalid response."), 502
    preferred = result.get("preferred_tier")
    if preferred not in {None, "", "affordable", "government", "private"}:
        preferred = None
    return jsonify(
        symptoms=str(result.get("symptoms", ""))[:4000],
        location_text=str(result.get("location_text", ""))[:500],
        preferred_tier=preferred or "",
    )


@user_bp.post("/api/voice-stt")
def voice_stt():
    """Proxy an optional browser audio upload to the configured Gnani Vachana STT API."""
    validate_csrf(request.headers.get("X-CSRF-Token") or request.form.get("csrf_token"))
    api_key = current_app.config.get("GNANI_STT_API_KEY", "")
    if not api_key:
        return jsonify(error="Gnani audio transcription is not configured; type or paste the transcript."), 503
    audio = request.files.get("audio")
    if audio is None or not audio.filename:
        return jsonify(error="Choose an audio recording first."), 400
    language = str(request.form.get("language", "en")).lower()
    language_code = {"bn": "bn-IN", "hi": "hi-IN", "en": "en-IN"}.get(language)
    if language_code is None:
        return jsonify(error="language must be bn, hi, or en"), 400
    endpoint = current_app.config.get("GNANI_STT_URL", "https://api.vachana.ai/stt/v3")
    parsed = urlparse(endpoint)
    if parsed.scheme != "https" or parsed.hostname != "api.vachana.ai":
        return jsonify(error="Gnani STT endpoint must be the secure Vachana API host."), 503

    audio_bytes = audio.read(1024 * 1024 + 1)
    if not audio_bytes or len(audio_bytes) > 1024 * 1024:
        return jsonify(error="Audio must be between 1 byte and 1 MB."), 400
    filename = Path(audio.filename).name[:120] or "voice-audio.webm"
    mime = audio.mimetype if audio.mimetype and audio.mimetype.startswith("audio/") else "application/octet-stream"
    boundary = "pulseline-" + uuid4().hex
    fields = [("language_code", language_code), ("preferred_language", language_code), ("format", "transcribe")]
    parts = []
    for name, value in fields:
        parts.extend((f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode(),))
    parts.extend((
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"audio_file\"; filename=\"{filename}\"\r\nContent-Type: {mime}\r\n\r\n".encode(),
        audio_bytes,
        f"\r\n--{boundary}--\r\n".encode(),
    ))
    outbound = Request(
        endpoint, data=b"".join(parts),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "X-API-Key-ID": api_key, "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(outbound, timeout=12) as response:
            result = json.loads(response.read(1024 * 1024).decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
        return jsonify(error="Gnani audio transcription is temporarily unavailable; type or paste the transcript."), 502
    transcript = result.get("transcript", result.get("text", "")) if isinstance(result, dict) else ""
    if not isinstance(transcript, str) or not transcript.strip():
        return jsonify(error="Gnani returned no transcript; type or paste the transcript."), 502
    return jsonify(transcript=transcript.strip()[:4000], language=result.get("detected_language_code", language) if isinstance(result, dict) else language)
