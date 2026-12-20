# PulseLine

PulseLine is a multilingual healthcare discovery and request-routing MVP for people who need help finding nearby care. It combines a mobile-friendly web portal with a provider inbox and an integration point for a voice agent. Patients can use it at no charge.

The pilot is designed for rural and underserved communities around Pandaveswar-Asansol in West Bengal, with a data model and routing flow that can be extended to other regions. The interface supports Bengali (`bn`), Hindi (`hi`), and English (`en`).

> PulseLine is a routing and coordination prototype. Facility seed data and map coordinates are illustrative and must be verified before being used to direct real patients. It does not diagnose conditions, guarantee bed availability, provide emergency dispatch, or replace medical advice.

## Why PulseLine exists

People may delay care because nearby facilities, likely costs, and booking paths are hard to compare, especially when information is not available in their preferred language or internet access is unreliable. PulseLine aims to make the first steps easier:

- Find and compare nearby facilities by location and care tier.
- Let web users submit a callback or health request without navigating several pages.
- Let callers reach a voice workflow through a configured pilot helpline and Gnani AI integration.
- Put web and voice requests into one queue for verified providers to review.
- Keep a request's patient phone number and call identifier intact as the request moves between facilities.

The patient-facing service is intended to be free. Government facilities carry a 0% commission rate. Private facilities use a 1-2% referral rate in the registration data and show the disclosure during provider registration only.

## Who uses it

### Patients and family members

People using a phone or browser can select a language, search by symptoms and location, compare facilities, and submit a health request. A request enters a ten-minute status tracker and is routed to the provider queue. The tracker displays whether a request is under review, claimed, passed onward, or expired.

### Healthcare providers

Hospitals, doctors, and nursing homes can register with their own username and password. Passwords are stored as hashes. An administrator must approve a provider account before it can access the live queue. Approved providers can review requests, claim an active request, pass it to the next ranked facility, and mark claimed work complete.

### Administrators

An administrator signs in with credentials configured through environment variables. The admin portal reviews provider applications, approves or rejects providers, and audits provider tier and commission settings.

### ASHA workers (planned)

The site includes a Future Plan section for ASHA Worker Integration. The roadmap describes emergency pre-alerts, home follow-ups, and referral tracking after government/API access is available. The integration is not implemented in this MVP.

## How the request flow works

```mermaid
flowchart LR
    U[Patient web request] --> R[Flask validation]
    V[Gnani AI call webhook] --> R
    R --> DB[(SQLite calls and bookings)]
    R --> Q[Ranked facility candidates]
    Q --> P[Approved provider inbox]
    P -->|Claim| C[Request claimed]
    P -->|Pass| N[Next ranked facility]
    C --> T[Patient status tracker]
    N --> T
```

1. A web form or voice webhook supplies the patient's phone, language, symptoms, location, and optional tier preference.
2. The backend validates the request and routes it using facility coordinates and Haversine distance. OpenStreetMap/Nominatim geocoding is attempted when available; routing has a safe local fallback.
3. If the person selected a tier, facilities in that tier are ranked by distance first. With no selection, the tier order is **affordable -> government -> private**, with distance used within the ordering.
4. The first facility becomes the active offer; later facilities are waiting candidates. The request and call records are committed to the shared SQLite database.
5. An approved provider sees the request in the Incoming / Unclaimed Requests queue. Claiming it assigns an unlinked active facility to the provider. Passing it activates the next ranked candidate.
6. Web health requests are tracked for ten minutes from the server-stored expiry time. A request that remains unclaimed expires and leaves the active provider queue.

Voice webhook retries are idempotent by `call_id`. `patient_phone` is the patient's real number; `from_number` is retained separately so a rotating callback line cannot replace the patient's contact number.

## What is in the MVP

- Bengali, Hindi, and English language selection.
- User registration and login.
- Location and symptom-based facility discovery and comparison.
- Web health request creation, callback request endpoint, and live request tracker.
- Optional ElevenLabs Listen readout for booking status pages, with private MP3 caching and browser speech fallback.
- Optional pre-generated Bengali, Hindi, and English IVR prompts for welcome, language selection, booking confirmation, and retry states.
- Provider registration, admin approval, and role-protected provider dashboard.
- Shared web and voice booking queue with claim, pass/escalation, and completion actions.
- Gnani AI webhook endpoint at `POST /webhooks/gnani-call`.
- Optional stage-demo browser speech/LLM fallback and a `DEMO_MODE` sample request helper.
- SQLite schema initialization and repeat-safe sample facility seeding.
- Responsive frontend templates and static assets served by Flask.

## Technology

| Part | Technology | Purpose |
| --- | --- | --- |
| Web server and API | Python, Flask | Routes, sessions, validation, and portal pages |
| Database | SQLite | MVP users, providers, facilities, calls, and booking queue |
| Password security | Werkzeug password hashing | Store password hashes rather than raw passwords |
| Configuration | `.env` / environment variables | Database path, secrets, admin login, and integrations |
| Routing | Haversine distance and OpenStreetMap/Nominatim fallback geocoding | Rank nearby facilities |
| Voice integration | Gnani AI webhook contract | Accept multilingual voice-agent call outcomes |
| Frontend | Jinja templates, HTML, CSS, JavaScript | User, provider, and admin portals |
| Production server | Gunicorn | WSGI serving on supported deployment hosts |

## Repository layout

```text
.
├── app.py                         # Root WSGI entry point (`app:app`)
├── backend/
│   ├── app.py                     # Flask application factory and blueprint wiring
│   ├── config.py                  # Environment-backed configuration
│   ├── db/
│   │   ├── connection.py          # Shared request-scoped SQLite connection
│   │   ├── schema.sql             # Tables and constraints
│   │   └── seed_hospitals.py      # Idempotent sample facility seed
│   ├── routes/                    # Auth, user, provider, admin, webhook routes
│   ├── services/                  # Routing, booking, demo, expiry, webhook logic
│   ├── scripts/                   # Local telephony-flow simulator
│   └── tests/                     # Flask and routing regression tests
├── frontend/
│   ├── templates/                 # Shared layout and portal templates
│   └── static/                    # CSS and JavaScript
├── docs/                          # Product, rules, design, architecture, task log
├── instance/                      # Default local SQLite database directory
├── .env.example                   # Environment variable template
├── Procfile                       # Gunicorn deployment command
└── requirements.txt               # Python dependencies
```

## Local development setup

Requirements: Python 3.12 or newer. Run commands from the repository root.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` before running the app. Set a long, random `SECRET_KEY` and change the example admin username/password. The admin account is environment-backed; the app does not create an admin row in SQLite.

Start the development server:

```bash
python app.py
```

Open `http://127.0.0.1:5000/`. For access from another device on the same LAN, run the Flask server on `0.0.0.0` (the root entry point does this) and use the host computer's local IP and port, for example `http://10.215.118.193:5000/`. Keep `SESSION_COOKIE_SECURE=false` for local HTTP. Use HTTPS and set it to `true` in production.

The schema is initialized when the Flask application starts. To insert or refresh the illustrative sample facilities, run:

```bash
python backend/db/seed_hospitals.py
```

The seeder uses the same `DATABASE_PATH` setting as the app and avoids inserting the same named facilities more than once.

## Configuration

| Variable | Required | Description |
| --- | --- | --- |
| `SECRET_KEY` | Production | Stable, private Flask session signing key. Never commit a real value. |
| `PORT` | No | Server port; defaults to `5000`. Deployment hosts commonly supply this. |
| `DATABASE_PATH` | No | SQLite file path; defaults to `instance/pulseline.sqlite3`. Relative paths resolve from the project root. |
| `FLASK_DEBUG` | No | Set to `true` for local debugging only. Keep off in production. |
| `SESSION_COOKIE_SECURE` | No | `false` for local/LAN HTTP; set `true` when served over HTTPS. |
| `ADMIN_USERNAME` | Yes for admin use | Administrator login name. |
| `ADMIN_PASSWORD` | Yes for admin use | Administrator password. Use a strong value. |
| `GNANI_WEBHOOK_SECRET` | Required for deployed Gnani intake | Bearer token, `X-Webhook-Token`, or HMAC key for `X-Gnani-Signature: sha256=<hex HMAC of raw JSON body>`. If unset, intake is closed unless the explicitly enabled development/demo bypass applies. |
| `GNANI_WEBHOOK_DEV_BYPASS` | No (`false`) | Allows unauthenticated webhook calls only when also running with Flask testing/debug or `DEMO_MODE=true`. Keep disabled for deployment. |
| `GNANI_STT_API_KEY` | No | Optional Vachana STT API key for the stage-demo audio upload; sent server-side in `X-API-Key-ID`. |
| `GNANI_STT_URL` | No (`https://api.vachana.ai/stt/v3`) | Secure Gnani Vachana STT endpoint. |
| `GNANI_BASE_URL` / `GNANI_API_KEY` | No | Alternate Vachana base URL and server-side API key names for stage-demo audio transcription. |
| `ELEVENLABS_WEBHOOK_SECRET` | Required for handoff webhook | Bearer token or `X-Webhook-Token` value accepted by the ElevenLabs call-status webhook. The endpoint is disabled when unset. |
| `ELEVENLABS_API_KEY` | No | Optional ElevenLabs credential used only for uncached readout generation and IVR asset generation. |
| `ELEVENLABS_VOICE_ID` | No | Default ElevenLabs voice used by optional audio features. |
| `ELEVENLABS_VOICE_ID_BN`, `ELEVENLABS_VOICE_ID_HI`, `ELEVENLABS_VOICE_ID_EN` | No | Optional per-language voice IDs for conversational intake playback; each falls back to `ELEVENLABS_VOICE_ID`. |
| `ELEVENLABS_MODEL_ID` | No | TTS model; defaults to `eleven_multilingual_v2`. |
| `ELEVENLABS_OUTPUT_FORMAT` | No | MP3 output format; defaults to `mp3_44100_128`. |
| `PILOT_HELPLINE` | No | Pilot number displayed in the user portal. The UI labels it as mapping to a future dedicated 1800 toll-free line. |
| `LLM_FALLBACK_URL` | No | Optional HTTPS JSON endpoint for the stage-demo voice fallback. |
| `LLM_FALLBACK_API_KEY` | No | Optional Bearer credential for the fallback endpoint. |
| `LLM_PRIMARY_URL`, `LLM_PRIMARY_API_KEY`, `LLM_PRIMARY_MODEL` | No | First OpenAI-compatible intake extraction endpoint; failures fall through to the configured LLM fallback and then Gemini when configured. |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | No | Optional Gemini OpenAI-compatible intake fallback (`gemini-2.5-flash` by default). |
| `DEMO_MODE` | No | Set `true` to show the provider-side sample request helper. Keep disabled outside demos unless needed. |

`.env.example` contains development placeholders. Do not use those placeholders as production secrets.

To pre-generate the four IVR prompt types in all three languages, set `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` in `.env`, then run:

```bash
python backend/scripts/generate_ivr_audio.py
```

Use `--language en` or `--prompt welcome` to generate a subset. Files are written under `frontend/static/audio/ivr/<lang>/`; unchanged text and synthesis settings reuse the existing file. The tracker Listen feature stores request-specific audio in `instance/audio_cache/` and falls back to browser speech when ElevenLabs is not configured or unavailable.

## Main routes

| Route | Use |
| --- | --- |
| `GET /` | User landing portal and health request form |
| `GET /user/portal` | User portal and facility discovery |
| `GET, POST /login` | User or provider login |
| `GET, POST /register/user` | User registration |
| `GET, POST /register/provider` | Provider application registration |
| `POST /api/health-requests` | Create a ten-minute web health request |
| `GET /requests/<id>` | Request tracker page |
| `GET /api/requests/<id>/status` | Current request status for tracker polling |
| `POST /user/api/call-request` | Web callback request flow |
| `POST /webhooks/gnani-call` | Gnani AI call result ingestion |
| `POST /webhooks/elevenlabs/call-status` | Authenticated disconnect/incomplete-intake handoff into the provider queue |
| `GET /provider/dashboard` | Approved provider live queue |
| `GET /provider/api/queue-fragment` | Provider queue refresh fragment |
| `POST /provider/api/bookings/<id>/claim` | Claim active offer |
| `POST /provider/api/bookings/<id>/pass` | Pass to next ranked facility |
| `POST /provider/api/bookings/<id>/complete` | Mark claimed request completed |
| `GET /admin/login` | Admin login |
| `GET /admin/dashboard` | Provider verification and tier audit portal |
| `POST /api/providers/<id>/verify` | Verify or reject a provider |

POST requests require the form CSRF token or the supported `X-CSRF-Token` header. Gnani webhook requests require the configured `GNANI_WEBHOOK_SECRET` in production.

## Facility data and tier rules

The current seed data provides illustrative facilities around Pandaveswar and Asansol. Names, approximate coordinates, contact details, and availability should be verified by an operator before use in a real care-routing workflow. Update facility records through a controlled data process; do not treat seed values as a live directory.

Routing rules are fixed:

- If the caller chooses `affordable`, `government`, or `private`, matching facilities are ranked by distance first.
- If no tier is selected, routing uses affordable, then government, then private, with nearby facilities first within each tier.
- Passing a request preserves its patient details and advances to the next candidate in that ranked queue.
- Government facility commission is `0.0`; private facility commission must be between `1.0` and `2.0`. The private referral disclosure appears only during provider registration.

## Running checks and simulations

Run the full automated suite:

```bash
python -m unittest discover -s backend/tests -v
```

Run the telephony simulation without a live call:

```bash
python backend/scripts/simulate_gnani_call.py
```

The simulation checks duplicate `call_id` idempotency, preserves the real patient number when `from_number` differs, exercises tier preference and default fallback, then passes and claims requests through the provider queue.

Optional JavaScript syntax check for the provider live queue:

```bash
node --check frontend/static/js/provider_queue.js
```

## Deployment

The `Procfile` starts the root WSGI application with Gunicorn:

```text
gunicorn app:app --bind 0.0.0.0:$PORT
```

For Render, Railway, or a similar host:

1. Install dependencies from `requirements.txt` and use the Procfile start command.
2. Set `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` in the host environment.
3. Set `SESSION_COOKIE_SECURE=true` when HTTPS is active.
4. Configure `DATABASE_PATH` to a persistent mounted disk location. SQLite data is lost if the host filesystem is ephemeral and no persistent volume is attached.
5. Configure `GNANI_WEBHOOK_SECRET` and provider webhook settings before connecting a real voice agent.
6. Seed and verify facility information against current local sources before routing real users.

Gunicorn is not supported on Windows; use `python app.py` for local Windows development.

## Current boundaries and next integrations

- This MVP uses SQLite. A production-scale multi-instance deployment should move to a database designed for concurrent distributed writes and update the data-access layer accordingly.
- Gnani AI is integrated through a webhook contract. Telephony number provisioning, call forwarding, and the voice agent's production configuration must be arranged with the relevant providers.
- Nominatim geocoding is best-effort and may fall back to local pilot coordinates. Validate location and facility results before making operational decisions.
- The user portal is not a medical diagnosis tool and does not dispatch ambulances.
- ASHA Worker workflows and government API integrations are roadmap items, not active integrations.

## Product and engineering documentation

The project requirements and locked constraints live in `docs/`:

- `docs/prd.md` - product requirements and pilot scope.
- `docs/rules.md` - product, security, routing, branding, and accessibility rules.
- `docs/architecture.md` - routes, data model, and system flow.
- `docs/design.md` - portal layouts, multilingual UX, and design tokens.
- `docs/tasks.md` - implementation checklist.
- `docs/updates.md` - changes and verification history.
