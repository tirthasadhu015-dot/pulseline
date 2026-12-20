PulseLine — Updates & Changelog (updates.md)

Chronological log of all locked product decisions, documentation milestones, and sprint progress for PulseLine.

[2026-12-19] — Sprint Planning & Documentation Lock

Added

prd.md: Complete Product Requirements Document covering user personas, dual-portal scope, Gnani AI voice flow, registration-only commission rules, non-functional requirements, and sprint KPIs.

architecture.md: Full system topology, conditional call forwarding setup, call_id-based idempotent webhook (POST /webhooks/gnani-call), Haversine routing & priority engine, SQLite schema, and pulseline/ repository layout.

design.md: UI/UX design system, accessible color tokens, multilingual typography (Noto Sans Bengali, Noto Sans Devanagari, Inter), portal layouts, voice UX script, and demo resilience states.

memory.md: Single-source-of-truth project context file capturing locked product, technical, and business model decisions.

rules.md: Mandatory branding, product, security, telephony, and UI/UX engineering rules.

tasks.md: 7-phase implementation and GTM execution checklist.

Changed / Locked Decisions

Branding: Locked product name as PulseLine and removed non-product branding from all documentation and UI specifications.

Hospital Priority Logic: Updated routing to be user-controlled first (preferred_tier: affordable | government | private), falling back to the default order Affordable → Government → Private only when no preference is given.

Provider Commission Policy: Locked 0% commission for government hospitals and a 1–2% referral commission disclosure for private hospitals shown strictly during registration (hidden from ongoing daily dashboards).

Telephony & Callback Handling: Confirmed pilot setup using Conditional Call Forwarding (busy / declined / unanswered) to Gnani AI via a virtual DID number, using call_id correlation so rotating/random outbound callback numbers never overwrite the patient's real mobile number.

Next Up

Begin Phase 1 & 2 (pulseline/ repository initialization, SQLite schema + seed hospitals, Flask auth & routing engine).

Prepare Phase 3 (Gnani AI 3-language prompt & webhook testing).

Execute 48-Hour GTM check by December 21, 2026 and 7-Day Review by December 26, 2026.


[2026-12-19] - Full Verification Pass

Verified

- Repository text scan: no non-product brand-name matches remain.
- Private referral disclosure is gated by private selection on provider registration and absent from provider dashboards.
- Duplicate Gnani webhook coverage confirms one call and booking per call_id and preserves patient_phone separately from from_number.
- Preference and default-tier routing, provider claim, and pass escalation are covered by automated tests.
- Verification suite: 9 tests passed.

[2026-12-20] - MVP Completion

Added

- Demo Mode helper gated by `DEMO_MODE=true`, with Bengali, Hindi, and English sample calls inserted into the provider queue and visibly marked as simulated.
- Demo endpoint safeguards: disabled-mode rejection, approved-provider check, CSRF validation, and sample-only contact data.

Verified

- Full automated suite: 12 tests passed, covering Demo Mode gating and injection, claim/pass escalation, idempotent webhooks, routing preferences and fallback, registration disclosure, and portal link/form/static asset resolution.
- JavaScript syntax checks passed for inline and static scripts. Internal links, form actions, and static asset routes resolved in Flask's test client.
- Headless browser runtime verification could not be run because Playwright's browser driver could not start in the restricted Windows environment.

[2026-12-20] - Unified Frontend Navigation

- Added the shared responsive navigation across user, provider, and admin templates, including the three-language switcher and role-aware portal/logout links.
- Confirmed admin authentication reads `ADMIN_USERNAME` and `ADMIN_PASSWORD` from the environment; the database initializer does not create an admin account. Example values remain documented in `.env.example` and must be replaced for local use.
- Verified all requested navbar routes render or redirect without 404s, and checked the mobile navigation breakpoint, expanded menu layout, and tap target sizing. Browser-rendered mobile inspection remains unavailable in this environment.

[2026-12-20] - CSRF and Local HTTP Session Fix

Changed files

- `backend/security.py`: added session clearing that retains the current CSRF token across login/logout, avoiding stale-token failures in open forms.
- `backend/routes/auth.py` and `backend/routes/admin_portal.py`: use CSRF-preserving session transitions; failed login and language changes retain the token.
- `backend/config.py`: made the development secret fallback stable and made Secure cookies an explicit environment setting, defaulting off for local/LAN HTTP.
- `.env.example` and `README.md`: documented `SESSION_COOKIE_SECURE=false` for HTTP and `true` for HTTPS deployments.
- `backend/tests/test_booking_flows.py`: added valid, missing, invalid, stale-after-failed-login, auth-transition, provider registration, language, and cookie-flag checks.

Verification checklist

- [x] All 18 automated tests pass.
- [x] Rendered user/admin tokens are accepted by their POST routes; missing and incorrect tokens return 400.
- [x] Login failures and auth transitions preserve CSRF tokens for open forms.
- [x] HTTP cookies omit `Secure` by default; HTTPS configuration adds it.
- [x] `git diff --check` passes.

[2026-12-20] - POST Form Token Regression Coverage

Changed files: `backend/security.py`, `backend/routes/auth.py`, `backend/routes/admin_portal.py`, `backend/config.py`, `.env.example`, `README.md`, and `backend/tests/test_booking_flows.py`.

Verification checklist

- [x] Rendered tokens work for user/provider registration, user/admin login, admin tier/status forms, language selection, and logout.
- [x] Missing and incorrect tokens are rejected with HTTP 400.
- [x] Failed login and login/logout transitions preserve the form token for active tabs.
- [x] Local HTTP session cookies omit `Secure`; explicit HTTPS configuration adds it.
- [x] Full suite: 19 tests passed.

[2026-12-20] - Health Request Countdown Frontend Integration

- Added the localized landing-page health request card and server-synced ten-minute status tracker, with live status polling and an expiry retry action.
- Connected web-direct requests to the shared booking queue and added pending-request expiration, patient details, facility address display, and provider countdowns.
- Added five-second provider queue refresh that preserves scroll position and defers updates while a queue control has focus.
- Migrated existing SQLite booking schemas to support request metadata and web-direct channel values; seeded facility addresses when absent.
- Verification: 21 automated tests passed, including request creation, claim/pass status, expiry/removal, legacy database migration, and all new JavaScript syntax checks. Flask route/static checks found no 404s. Browser console and rendered mobile viewport checks could not be run in this environment.

[2026-12-20] - Provider Booking Visibility and Database Path Alignment

- Root cause: provider queue reads were limited to active offers and assigned candidate states, leaving waiting/unclaimed candidates without a dedicated inbox section; the seed command also ignored app database path normalization in some invocation contexts.
- Changed `backend/routes/provider_portal.py`, `frontend/templates/provider/_booking_queue.html`, and `frontend/static/js/provider_queue.js` to show provider-scoped offered/waiting requests separately from assigned bookings and refresh both sections together. Role and facility checks remain in place.
- Changed `backend/config.py` and `backend/db/seed_hospitals.py` so relative database paths resolve from the project root and the seeder honors `DATABASE_PATH`; the seed command reports the actual target.
- Added `backend/tests/test_database_paths.py` and booking flow coverage for voice booking persistence, provider visibility, and claim status persistence.
- Verification: full automated suite, simulation script, provider queue JavaScript syntax, and `git diff --check`.

[2026-12-20] - Runtime Diagnosis: Unlinked Facilities Hid New Bookings

Evidence from the project runtime (before the query fix):

- `create_app()` loaded `DATABASE_PATH` as `C:\Users\TIRTHA SADHU\OneDrive\Desktop\Pulseline\instance\pulseline.sqlite3`; `get_db()` opens exactly `current_app.config['DATABASE_PATH']`. The app factory runs `init_db()` on that same path.
- SQLite files found before cleanup: `instance/pulseline.sqlite3` (runtime DB) and `backend/tests/.test-452b10bb242c434a843ab2c17f4aa2bf.sqlite3` (ignored test artifact, created 2026-12-20 00:40:41, not used by the app). Removed that stale test artifact. The simulator creates its own temporary test DB. Runtime counts were calls=3, bookings=3, booking_candidates=12, hospitals=4, providers=1.
- The approved runtime provider was id=1, facility name `DR. Ashok`. The newest booking was id=3, channel=`web_direct`, status=`offered`, request_status=`pending_claim`, active_hospital_id=3, created_at=`2026-12-20T04:29:58Z`; its hospital was `VijaySudha Healthcare, Pandaveswar`, provider_id=NULL.
- The previous Provider Portal query joined hospitals only where `h.provider_id = p.id` or an unlinked hospital name exactly matched `p.facility_name`. Neither condition matched the active hospital, so the dashboard and queue fragment returned no booking despite the write being committed to the runtime DB.
- After the fix, the actual configured DB query returned booking id=3 once as `pending_claim` for provider id=1.

Booking write contract:

- `POST /api/health-requests` (`backend/app.py` URL rule; handler in `backend/routes/user_portal.py`) validates input, then calls `create_health_request()` → `process_gnani_call()`. SQL inserts a `calls` row (`patient_mobile`, `patient_phone`, `from_number`, `language`, symptoms/location/preference, status=`booking_created`), a `bookings` row (`channel='web_direct'`, status=`offered` when a candidate exists, `active_hospital_id`=first ranked hospital, `request_status='pending_claim'`, created_at from the request or `CURRENT_TIMESTAMP`), and one `booking_candidates` row per ranked hospital (`hospital_id`, one-based position, candidate status=`offered` for first and `waiting` after). The transaction commits in `process_gnani_call()`.
- `POST /webhooks/gnani-call` uses the same `process_gnani_call()` write and DB connection; voice webhook channel is normally `voice` or normalized from `tollfree_forwarded` to call channel `voice`. Booking channel retains the submitted supported channel. Initial booking status is `offered` if candidates exist, else `exhausted`; request_status may be NULL. `created_at` uses the supplied timestamp or SQLite `CURRENT_TIMESTAMP`.
- `POST /user/api/call-request` calls the same processor with channel=`web`; `POST /provider/api/demo/pending-claim` calls `create_demo_booking()` which inserts calls/bookings/candidates and commits with channel=`demo`. The voice-assist endpoint only parses speech and does not insert a booking.
- Booking columns do not include `provider_id`, `hospital_id`, `user_id`, `district`, or `region`. Hospital ownership is `hospitals.provider_id`; the active facility is `bookings.active_hospital_id`; ranked associations are `booking_candidates.hospital_id`. Language is stored on calls and bookings. No booking `user_id` is written.

Provider Portal reads and access:

- `GET /provider/dashboard` checks session `account_type='provider'`, loads provider by `session.account_id`, and renders `provider/dashboard.html`. Unapproved providers receive empty incoming/assigned lists. Approved providers expire timed-out requests, then query incoming and assigned bookings.
- `GET /provider/api/queue-fragment` repeats the provider session and approved-status checks and returns `provider/_booking_queue.html` with `incoming_bookings` and `assigned_bookings`.
- Both views use `_provider_bookings()`: joins providers → hospitals → booking_candidates → bookings; incoming candidate states are offered/waiting and booking status must be offered; assigned candidate states are claimed/passed. Expired requests are excluded. Results order by `b.created_at DESC, b.id DESC`, with no SQL limit. The template renders both lists in separate sections; five-second refresh replaces the full queue fragment.
- `POST /provider/api/bookings/<id>/claim` and `/pass` require a provider session, approved provider, and CSRF token. They select the live offered candidate for the active hospital, enforce expiry and active status, then update candidate and booking status transactionally. `POST /provider/api/bookings/<id>/complete` requires the claimed candidate owned by the current provider. `POST /provider/api/demo/pending-claim` also requires approved provider access and `DEMO_MODE`.

Fix and verification:

- Incoming reads now include the active offered candidate at an unlinked active hospital (`h.provider_id IS NULL`), while linked hospitals remain provider-scoped. Waiting candidates for unlinked hospitals are not fanned out as claimable cards. Claiming an unlinked active offer binds that hospital to the approved claiming provider inside the existing immediate transaction; concurrent claims still serialize and the second provider cannot claim the now-owned offer.
- Added a Flask client regression that logs in through `/login`, creates a request through `/api/health-requests` with a provider name that does not match a hospital, asserts the booking id and patient name appear on `/provider/dashboard`, then claims it and checks both booking status and hospital provider_id.
- Manual runtime query after fix returned booking id=3 once. Verification: all 24 automated tests passed; `python backend/scripts/simulate_gnani_call.py` passed; `node --check frontend/static/js/provider_queue.js` passed; `git diff --check` passed (Git reported only existing LF/CRLF normalization notices).

[2026-12-20] - Cached Multilingual Booking Readout

- Added a Listen control to the ten-minute request tracker. It requests a localized booking/status/address readout from `GET /user/api/voice/tts?booking_id=<id>&lang=<bn|hi|en>`.
- The endpoint checks the signed session's web-request ownership or an approved provider's relationship to an active/claimed candidate before disclosing booking details.
- ElevenLabs MP3 output is cached in `instance/audio_cache/` using SHA-256 of NFC-normalized text, language, and voice ID. Repeated requests reuse the cached file. Missing credentials and synthesis failures return a browser-speech fallback payload with HTTP 200.
- Added optional `.env` settings `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL_ID`, and `ELEVENLABS_OUTPUT_FORMAT`. No API key is stored in source control. The ElevenLabs API is called only when a request needs uncached audio and credentials are configured.
- Added `backend/scripts/generate_ivr_audio.py` for pre-generating static welcome, language-selection, booking-confirmation, and retry prompts in Bengali, Hindi, and English. Run `python backend/scripts/generate_ivr_audio.py`; use `--language en` or `--prompt welcome` to limit output. The generated assets are content-addressed by prompt text and synthesis configuration and written under `frontend/static/audio/ivr/<lang>/`.
- Verification coverage checks MP3 response and cache reuse, missing-key fallback, and rejection from an unrelated browser session. Full test/syntax/diff verification is recorded after execution.
- Verification: all 26 automated tests passed; `node --check frontend/static/js/booking_readout.js`, Python compilation, and CLI `--help` checks passed; `git diff --check` passed.

[2026-12-20] - Gnani Intake with ElevenLabs Spoken Replies

- Kept Gnani AI responsible for telephony and speech-to-text intake. `POST /webhooks/gnani-call` continues to pass the extracted payload into `process_gnani_call()` and the existing routing/candidate queue.
- TTS runs only after `process_gnani_call()` commits. The webhook creates a short localized confirmation or no-booking reply, attempts cached ElevenLabs synthesis with a 1.5 second per-attempt timeout and one retry, and returns reply text if synthesis is unavailable or fails. The booking timestamp/expiry and Provider Portal queue do not depend on TTS success.
- Added `calls.voice_provider`, `calls.tts_status`, and `calls.audio_cache_hit`; existing databases receive these columns through startup migration. Values contain no credentials. Duplicate webhook deliveries do not call TTS again.
- Updated the architecture doc with the hybrid flow and call diagnostics. Verification: all 28 automated tests passed, including bounded retry and simulated TTS timeout cases confirming the webhook returns the persisted booking and logs fallback state. Python compilation and `git diff --check` passed (Git reported only LF/CRLF normalization notices).

[2026-12-20] - Authenticated ElevenLabs Disconnect Handoff

- Added `POST /webhooks/elevenlabs/call-status`, protected by the required `ELEVENLABS_WEBHOOK_SECRET` as Bearer token or `X-Webhook-Token`.
- Added `voice_handoff_events` with a unique event ID, call SID, booking link, process state, and callback summary. Replays return the prior booking; an interrupted `received` event can retry through the booking service, whose unique call ID prevents duplicate booking creation. Reusing an event ID for another call is rejected with 409.
- Disconnect and incomplete-intake events with a real patient phone enter `process_gnani_call()` as an unclaimed `pending_claim` booking with a ten-minute expiry. The existing Provider queue can claim/pass it; the Admin dashboard now shows incoming unclaimed requests and the event type.
- Updated `.env.example`, README, architecture, and tasks with the webhook secret and endpoint contract.
- Verification: all 29 automated tests passed. Coverage checks invalid auth, duplicate and conflicting event delivery, one persisted booking, provider visibility/claim, and Admin visibility. Python compilation and `git diff --check` passed (Git reported only LF/CRLF normalization notices).

[2026-12-20] - ElevenLabs Configuration and Error Handling Audit

- Changed `backend/config.py` to load the repository-root `.env` by absolute path, independent of the current working directory; process environment values still take precedence.
- Confirmed `.env.example` includes `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, and `ELEVENLABS_MODEL_ID=eleven_multilingual_v2`. `.gitignore` excludes `.env`, `instance/audio_cache/`, and `frontend/static/audio/ivr/`.
- Consolidated TTS HTTP handling in `backend/services/voice_audio.py`: correct `xi-api-key` header, ElevenLabs text-to-speech endpoint, MP3 output, bounded timeout/retry, and safe messages for 401/403, 429, rejected requests, empty audio, and network failures. Cache and static output directories are created when needed.
- Updated the readout route and client to expose the helpful fallback message while preserving browser-speech fallback; the IVR generation CLI reports credential/API failures safely.
- Added tests for environment example/config path, cache reuse and request headers, missing credentials, invalid key, rate limiting, and unreachable API. Live generation command (with user-configured credentials): `python backend/scripts/generate_ivr_audio.py --language en --prompt welcome`.
- Changed files: `.env.example`, `.gitignore`, `README.md`, `backend/config.py`, `backend/services/voice_audio.py`, `backend/routes/user_portal.py`, `backend/routes/webhooks.py`, `backend/scripts/generate_ivr_audio.py`, `frontend/static/js/booking_readout.js`, `backend/tests/test_booking_flows.py`, `docs/tasks.md`, and `docs/updates.md`.
- Verification: all 30 automated tests passed; Python compilation, IVR CLI help, booking readout JavaScript syntax, `.env`/cache ignore checks, and `git diff --check` passed. `.env` is ignored and is not tracked.

[2026-12-20] - Authenticated Gnani Intake Normalization

- Audited Gnani references: `GNANI_WEBHOOK_SECRET` is loaded from the root `.env` through `backend/config.py`; no Gnani secret is embedded in source. Added `GNANI_WEBHOOK_DEV_BYPASS=false` to `.env.example`. With a configured secret the webhook accepts a matching Bearer token, `X-Webhook-Token`, or `X-Gnani-Signature` HMAC-SHA256 signature. With no secret it returns 503 unless the bypass is explicitly enabled and the app is in testing/debug/demo mode.
- Kept `POST /webhooks/gnani-call` and added `POST /webhooks/gnani/call-status`. Both normalize Gnani call/session/event IDs, language aliases, caller phone aliases, transcript, district/location, and hospital preference into `process_gnani_call()`. Outbound `from_number` is never used as the patient phone. Disconnect/incomplete intake creates a ten-minute `pending_claim` request when a patient phone is supplied.
- Booking and candidate rows are committed by the shared writer before ElevenLabs synthesis starts. Existing cached MP3, bounded timeout/retry, text fallback, and call diagnostics remain intact. The LLM/Gemini-compatible fallback configuration and user voice-assist flow were not changed.
- Changed files: `.env.example`, `README.md`, `backend/config.py`, `backend/routes/webhooks.py`, `backend/tests/test_booking_flows.py`, `docs/updates.md`, and `docs/tasks.md`.
- Verification: `python -m unittest backend.tests.test_booking_flows` passed (28 tests), including alias normalization, duplicate delivery, invalid auth, HMAC auth, and provider dashboard visibility.

[2026-12-20] - Stage Demo Voice Input Resilience

- Hardened Browser Speech Recognition errors (`not-allowed`, `network`, `audio-capture`, and `service-not-allowed`) with short inline guidance. The transcript field receives focus and Process transcript remains available for manual entry.
- Added optional audio file upload to `POST /user/api/voice-stt`, proxied server-side to `https://api.vachana.ai/stt/v3` using `GNANI_STT_API_KEY` (`X-API-Key-ID`). The route validates CSRF, language, file size and endpoint host, and returns a recoverable response when no key or upstream service is available.
- Process transcript now tries the selected LLM field extraction when requested, falls back to using the transcript as symptoms, and submits the callback form through the existing `/user/api/call-request` handler and shared booking writer. Requests therefore keep existing SQLite persistence, routing, and Provider Portal visibility.
- Added `GNANI_STT_API_KEY` and `GNANI_STT_URL` placeholders to `.env.example`. Verification: `python -m unittest backend.tests.test_booking_flows` passed (29 tests); focused stage voice pipeline test, `node --check frontend/static/js/user_portal.js`, and `python -m compileall -q backend` passed.

[2026-12-20] - Multi-Turn Stage Voice Intake and LAN Fallback

- Root cause: LLM fallback still entered the browser SpeechRecognition handler, which can fail on plain HTTP LAN, and transcript processing used one-shot extraction without retaining intake state.
- LLM mode now uses MediaRecorder and server-side Gnani Vachana STT where microphone capture is available; when HTTP LAN or device permissions block recording, a concise message focuses Voice transcript for manual input. LLM mode never calls Web Speech.
- `/user/api/voice-assist` tracks symptoms, patient name, contact number, location, urgency, and hospital preference across turns. It merges new transcript and form values, asks one short localized follow-up for a missing field, and creates a pending booking through `create_health_request()` once intake is complete. The primary OpenAI-compatible endpoint, configured fallback, and optional Gemini endpoint are attempted in order; local fallback keeps the route responsive if all providers fail.
- Added `bookings.urgency_level` migration and Provider Portal display. Optional ElevenLabs synthesis runs after booking commit and falls back to localized confirmation text.
- Changed files: `.env.example`, `README.md`, `backend/config.py`, `backend/db/schema.sql`, `backend/db/connection.py`, `backend/routes/user_portal.py`, `backend/routes/provider_portal.py`, `backend/services/gnani_webhook.py`, `backend/services/health_requests.py`, `frontend/templates/user/portal.html`, `frontend/templates/provider/_booking_queue.html`, `frontend/static/js/user_portal.js`, `backend/tests/test_booking_flows.py`, `docs/architecture.md`, `docs/updates.md`, and `docs/tasks.md`.
- Manual check: open `http://10.215.118.193:5000/`, select LLM fallback, and press Start voice input. Confirm the HTTP LAN guidance appears without a speech-recognition error, Voice transcript gets focus, and manual text can be processed. Enter partial details and follow the prompts; confirm a booking ID and Incoming / Unclaimed Provider card. For audio capture, use HTTPS or localhost and configure `GNANI_API_KEY`. Automated verification: `python -m unittest discover -s backend/tests` passed (36 tests), including partial intake, fallback endpoint retry, complete persistence/provider visibility, and LLM-mode Web Speech bypass; JavaScript syntax and Python compilation passed.

[2026-12-20] - Conversational AI Intake UI and APIs

- Replaced the single transcript action with a guided User Portal experience: Start AI Voice Intake, current question, live conversation log, Replay Question, editable details, and Send for Doctor Approval. Browser speech, LLM/MediaRecorder mode, and audio upload remain available; HTTP LAN mic guidance explicitly points users to `127.0.0.1` or HTTPS while preserving typed input.
- Added `/api/voice-agent/turn`, `/api/voice-agent/speak`, and `/api/voice-agent/submit` aliases. Turn state and collected fields are kept in SQLite under a random session ID; the Flask cookie carries only that ID. Audio turns try Gnani STT first, then return a safe typed-answer prompt. Question playback uses the cached ElevenLabs MP3 layer with browser `speechSynthesis` fallback.
- Final edited details go through `create_health_request()` into the same routed pending-claim queue with a ten-minute expiry. Submit returns the `/requests/<id>` tracker URL. Per-language ElevenLabs voice IDs can be set through `ELEVENLABS_VOICE_ID_BN`, `_HI`, and `_EN`, each falling back to the existing generic voice ID. Secrets and audio provider errors are not logged.
- Verification: turn sequence through booking creation, audio missing-key fallback, speech fallback, model partial/full extraction, fallback endpoint retry, and Provider Portal visibility are covered by Flask tests. `python -m unittest discover -s backend/tests` passed (39 tests); `node --check frontend/static/js/user_portal.js`, `python -m compileall -q backend`, and `git diff --check` passed. No live external API credentials were used.

[2026-12-20] - Start AI Voice Intake Button Binding Fix

- Root cause: the template button ID was `start-ai-intake`, while the intended User Portal control ID is `start-voice-intake`. The click handler therefore did not match the expected DOM hook used by the stage page.
- Renamed the rendered button to `start-voice-intake`, retained a compatibility lookup for the old ID, and made its listener binding optional so a missing control cannot abort the rest of the voice script.
- Added JSON content-type checking before parsing API responses. If an endpoint returns an HTML error page or the network fails, the UI shows a concise typed-input fallback instead of a JSON parse exception. No API key or secret values are logged.
- Verified no-key `/api/voice-agent/turn`, `/speak`, and `/submit` responses are JSON, the button ID matches its handler, submitted intake redirects to `/requests/<id>`, and the created request appears in the Provider Portal. `python -m unittest discover -s backend/tests` passed (40 tests); `node --check frontend/static/js/user_portal.js`, Python compilation, and `git diff --check` passed.

[2026-12-20] - ElevenLabs Guided Question Playback

- `/api/voice-agent/speak` uses the configured root `.env` values, resolves per-language voice IDs with the generic ID fallback, and returns MP3 bytes with `audio/mpeg` and `Cache-Control: no-store`.
- Missing credentials and provider failures return `{ok: false, fallback: 'browser_tts', reason: ...}`. Upstream HTTP failures log only status code and sanitized request ID; no credential or provider response body is logged.
- Start AI Voice Intake and every subsequent guided question now speak automatically; Replay Question uses the same Blob/object-URL playback function. It awaits `audio.play()`, revokes the URL on `ended`, and uses browser speech only for a declared fallback, a network failure, or a rejected audio play. The UI shows an ElevenLabs, Browser TTS, or Error badge.
- Added MP3 MIME/no-store, language voice selection, structured failure/log redaction, and frontend playback handling tests. Verification: `python -m unittest discover -s backend/tests` passed (42 tests); JavaScript syntax, Python compilation, and `git diff --check` passed. No live ElevenLabs request was made.
