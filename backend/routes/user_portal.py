"""Multilingual patient portal, call-back requests, and stage voice fallback."""

from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for

from ..db.connection import get_db
from ..security import csrf_token, validate_csrf
from ..services.gnani_webhook import process_gnani_call
from ..services.routing import geocode_address, rank_facilities

user_bp = Blueprint("user_portal", __name__, url_prefix="/user")
SUPPORTED_LANGUAGES = {"bn", "hi", "en"}
FALLBACK_LOCATION = (23.70, 87.29)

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
