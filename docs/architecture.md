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

Stage Demo Fallback: Browser Web Speech API + LLM flow posting to the same /api/bookings queue in case of venue network or call-forwarding delay.

6. Core Data Model (Relational / SQLite Draft)

users: id, name, phone, email, preferred_lang, password_hash, created_at

providers: id, facility_name, role (hospital | doctor | nursing_home), facility_type (affordable | government | private), commission_rate (0.0 for government, 1.0–2.0 for private), lat, lng, username, password_hash, verified, created_at

bookings: id, call_id (UNIQUE), channel (voice | web_direct | demo; legacy tollfree_forwarded/web_call_request values remain accepted), patient_name, patient_phone, language, location_text, symptoms, preferred_tier, active_hospital_id, expires_at, request_status (pending_claim | claimed | passed | expired | completed), status (offered | claimed | exhausted), created_at

asha_workers (future): id, name, phone, block_code, assigned_provider_id, active

7. API & Route Contract

GET / — PulseLine User Portal & language switcher

POST /auth/register, POST /auth/login, POST /auth/logout — User & provider authentication

POST /api/call-request — Web callback request intake

POST /api/health-requests — Web-direct health request into the shared booking queue

GET /requests/<id>, GET /api/requests/<id>/status — Ten-minute live health request tracker

POST /webhooks/gnani-call — Idempotent Gnani AI call completion webhook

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
