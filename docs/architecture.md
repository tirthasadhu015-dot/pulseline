PulseLine — System Architecture (architecture.md)

1. Overview

Project Name: PulseLine

Event Context: Founders' House Kolkata Edition 1.0 (AIC Techno / Offbeat CCU)

Core Goal: Enable people in rural and underserved communities (starting around Pandaveswar–Asansol) to discover, compare, and book nearby affordable healthcare via a 3-language (Bengali, Hindi, English) toll-free/helpline Gnani AI voice agent and two dedicated web portals, backed by manual hospital verification.

Patient Cost: ₹0 (free to call, discover, and book).

2. System Topology & Portals

User Web Portal (/)

User registration & login.

Language switcher (bn, hi, en).

Symptom & location search, hospital/service comparison, and booking history.

Prominent Helpline Number display + Call Request button (for web-enabled users requesting a callback).

Provider & Admin Portal (/provider, /admin)

Registration & login for Hospitals, Doctors, and Nursing Homes (providers set their own username and password, securely hashed in the database).

Registration-Only Commission Disclosure:

government: 0% commission (no commission clause displayed).

private: 1–2% referral commission notice displayed only during registration (not repeated on daily provider dashboards).

Provider Dashboard: Manage beds/slots, view incoming pending_claim requests (patient's real mobile number, symptoms, location, urgency tag), and click Verify & Claim or Reject & Pass.

Admin Dashboard: Approve/verify facilities, audit tier tags (affordable, government, private), and monitor referral metrics.

Future Plan Component (Roadmap Tab/Section)

Dedicated section documenting ASHA Worker Integration once government/API access is secured (emergency pre-alerts, home first-aid follow-ups, and referral tracking).

3. Telephony & Gnani AI Call Flow

Conditional Call Forwarding (Pilot Helpline)

Rural callers dial the PulseLine pilot helpline (currently a personal mobile number, labeled as mapping to a dedicated 1800 toll-free line post-KYC).

Normal answer → standard human conversation.

Busy / declined / unanswered → carrier conditional forwarding routes the call to a virtual/DID number bound to Gnani AI.

Voice Agent Session (bn / hi / en)

Greets the caller in Bengali, Hindi, or English.

Collects symptoms, location, optional preferred_tier (affordable | government | private), and final seat_confirmed (yes/no).

Outbound callbacks may use a rotating/random voice-pool number; session correlation relies on a unique call_id so the patient's real mobile number is always preserved for the hospital dashboard.

Webhook Ingestion

Gnani AI posts structured call outcomes to POST /webhooks/gnani-call with strict idempotency on call_id.

Hybrid Voice Output

Gnani AI remains responsible for telephony, caller interaction, and speech-to-text. The webhook validates the extracted fields and calls the same `process_gnani_call()` service used by the existing booking flow. That service commits the call, booking, and candidate queue before the webhook attempts any TTS request.

After commit, the webhook prepares a short localized confirmation or no-booking/disconnect reply in Bengali, Hindi, or English. If ElevenLabs credentials are configured, it synthesizes the reply with a short timeout and at most one retry. MP3 bytes are cached under `instance/audio_cache/`, keyed by SHA-256 of normalized text, language, and voice ID. The webhook response carries the reply text and optional base64 audio; if TTS is absent or fails, the short reply text is returned as the fallback. TTS latency therefore cannot hold the SQLite booking transaction or alter the server-created ten-minute expiry timestamp.

Each call records `voice_provider`, `tts_status`, and `audio_cache_hit` after the booking transaction finishes. These fields contain provider/status metadata only and never credentials. Duplicate `call_id` webhooks return the original booking result without repeating synthesis.

Optional ElevenLabs Call-Status Handoff

`POST /webhooks/elevenlabs/call-status` accepts authenticated `call_disconnected`, `disconnected`, `incomplete`, `intake_incomplete`, and `no_answer` events. `ELEVENLABS_WEBHOOK_SECRET` is required; requests may provide it as a Bearer token or `X-Webhook-Token`. `event_id` (or `id`) is the unique event key, with a deterministic `call_sid:event_type` fallback. `call_sid` identifies the call. The endpoint requires the patient's real `patient_phone`; it never substitutes `from_number`.

The handler reserves the event key in `voice_handoff_events`, then reuses `process_gnani_call()` with `channel='voice'`, `seat_confirmed='yes'`, and `request_status='pending_claim'`. It supplies a ten-minute expiry and lets the existing router create the active offer and waiting candidates. A disconnect/incomplete event therefore appears as Under Review in the Provider Portal and in the Admin Portal's incoming request list. Booking persistence remains idempotent through the existing unique call ID, while the event table independently deduplicates retries by event ID. Event reservation and completion updates use SQLite transactions; a retry can resume an event left in `received` state after an interrupted request.

4. Routing & Priority Engine

User Choice First: If preferred_tier is explicitly selected by the caller or web user, filter and rank matching facilities by distance (Haversine formula over geocoded coordinates via Nominatim/OpenStreetMap) first.

Default Fallback: If no preference is provided, automatically rank by distance within the default priority order:

affordable

government

private

Pass / Escalation Flow: If a hospital clicks Reject & Pass, the backend reassigns assigned_provider_id to the next highest-priority facility in the queue while keeping call_id and patient_phone intact.

5. Tech Stack

Backend: Python (Flask) + .env configuration.

Database: SQLite (MVP/sprint) or MongoDB (production scaling).

Auth & Security: Password hashing (Werkzeug / bcrypt), session/CSRF protection, webhook signature verification, and unique call_id constraint.

Voice AI: Gnani AI (Bengali, Hindi, English STT/TTS/voice agent).

Stage Demo Fallback: Browser speech where supported; LLM mode uses MediaRecorder and server-side Vachana STT where available, then posts complete intake to the same booking queue. Plain HTTP LAN microphone failures leave the transcript field available for manual entry.

The structured stage intake retains symptoms, patient name, contact number, location, urgency, and facility preference across turns. It asks one concise Bengali, Hindi, or English follow-up for the first missing field and creates a ten-minute `pending_claim` booking through `create_health_request()` once complete. The primary OpenAI-compatible endpoint is tried before the configured LLM fallback and optional Gemini endpoint. A safe local fallback returns a follow-up prompt when all model endpoints fail. Optional ElevenLabs confirmation synthesis runs after the booking commits.

Question playback reads `ELEVENLABS_API_KEY`, the language-specific `ELEVENLABS_VOICE_ID_BN|HI|EN` with `ELEVENLABS_VOICE_ID` fallback, and `ELEVENLABS_MODEL_ID` (default `eleven_multilingual_v2`). Successful MP3 playback uses an object URL and revokes it when playback ends. Missing credentials or provider errors return JSON with `fallback='browser_tts'`; upstream HTTP failures log only status code and provider request ID. The frontend marks ElevenLabs, Browser TTS, or Error visibly.

6. Core Data Model (Relational / SQLite Draft)

users: id, name, phone, email, preferred_lang, password_hash, created_at

providers: id, facility_name, role (hospital | doctor | nursing_home), facility_type (affordable | government | private), commission_rate (0.0 for government, 1.0–2.0 for private), lat, lng, username, password_hash, verified, created_at

calls: call_id (PRIMARY KEY), channel, patient_phone, from_number, language, symptoms, location_text, status, voice_provider, tts_status, audio_cache_hit, created_at

bookings: id, call_id (UNIQUE), channel (voice | web_direct | demo; legacy tollfree_forwarded/web_call_request values remain accepted), patient_name, patient_phone, language, location_text, symptoms, preferred_tier, active_hospital_id, expires_at, request_status (pending_claim | claimed | passed | expired | completed), status (offered | claimed | exhausted), created_at

asha_workers (future): id, name, phone, block_code, assigned_provider_id, active

7. API & Route Contract

GET / — PulseLine User Portal & language switcher

POST /auth/register, POST /auth/login, POST /auth/logout — User & provider authentication

POST /api/call-request — Web callback request intake

POST /api/health-requests — Web-direct health request into the shared booking queue

GET /requests/<id>, GET /api/requests/<id>/status — Ten-minute live health request tracker

POST /webhooks/gnani-call — Idempotent Gnani AI call completion webhook
POST /webhooks/elevenlabs/call-status — Authenticated disconnect/incomplete-intake handoff

POST /api/voice-agent/turn — Session-backed, multilingual intake turn; accepts transcript or audio and returns current fields plus the next question
POST /api/voice-agent/speak — Cached ElevenLabs MP3 question playback (`audio/mpeg`, `Cache-Control: no-store`) with structured browser speech fallback
POST /api/voice-agent/submit — Validates edited intake, writes through the shared health-request service, and returns the live tracker URL

GET /provider/dashboard, POST /api/bookings/<id>/claim, POST /api/bookings/<id>/pass — Provider verification queue

GET /admin/dashboard, POST /api/providers/<id>/verify — Admin moderation & tier auditing

8. Suggested Repository Layout

 pulseline/
 ├── app.py                  # Root WSGI compatibility entry point
 ├── backend/
 │   ├── app.py
 │   ├── config.py
 │   ├── security.py
 │   ├── db/
 │   │   ├── schema.sql
 │   │   └── seed_hospitals.py
 │   ├── services/
 │   │   ├── routing.py      # Haversine distance + user-choice/default tier ranking
 │   │   └── gnani_webhook.py
 │   ├── routes/
 │   │   ├── auth.py
 │   │   ├── user_portal.py
 │   │   ├── provider_portal.py
 │   │   ├── admin_portal.py
 │   │   └── webhooks.py
 │   ├── scripts/
 │   └── tests/
 ├── frontend/
 │   ├── templates/
 │   │   ├── user/
 │   │   ├── provider/
 │   │   └── admin/
 │   └── static/
 ├── requirements.txt
 └── .env.example
