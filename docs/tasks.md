# Completed checklist

## Full verification pass

- [x] Scan repository text for non-product brand names; no matches remain.
- [x] Keep the private referral commission disclosure conditional on the provider registration form's private facility selection.
- [x] Confirm the provider dashboard does not repeat commission disclosure.
- [x] Verify duplicate Gnani webhooks create one call and one booking while preserving the patient's phone number.
- [x] Verify preferred-tier routing and default affordable → government → private fallback routing.
- [x] Verify provider booking claim and pass-to-next-hospital flows.

## MVP completion

- [x] Add a Demo Mode helper gated by `DEMO_MODE=true`, with localized sample calls clearly marked as non-contactable.
- [x] Confirm Demo Mode is hidden and its endpoint is blocked when disabled.
- [x] Verify internal portal links, form actions, static assets, and JavaScript syntax.
- [x] Run the automated suite: 12 tests passed, including demo injection, claim/pass, and routing flows.

## Provider booking visibility fix

- [x] Align configured app and hospital seeder database paths, including relative `DATABASE_PATH` values.
- [x] Show provider-authorized offered and waiting requests in a dedicated Incoming / Unclaimed Requests section alongside assigned bookings.
- [x] Keep queue refresh rendering both sections and preserve provider authorization and active-facility scoping.
- [x] Cover voice booking persistence, provider queue visibility, claim status updates, and configured seed database selection with automated tests.
- [x] Record the root cause, changed files, and verification steps in `docs/updates.md`.

## Booking status audio readout

- [x] Add an optional ElevenLabs TTS endpoint with request ownership and approved-provider checks.
- [x] Cache generated MP3 audio under `instance/audio_cache/` by normalized text, language, and voice ID.
- [x] Add a localized Listen control and browser-speech fallback for missing credentials or synthesis failures.
- [x] Add the optional multilingual IVR prompt generator for `frontend/static/audio/ivr/<lang>/`.
- [x] Document ElevenLabs environment keys and the generation command; verify cached serving, missing-key fallback, and unauthorized access.
- [x] Keep Gnani AI intake/STT connected to the existing booking service and add post-commit ElevenLabs confirmation synthesis with bounded timeout/retry and text fallback.
- [x] Add non-secret voice provider, TTS result, and cache-hit call diagnostics with a startup migration for existing SQLite files.

## Voice disconnect handoff

- [x] Add an authenticated ElevenLabs call-status endpoint with event ID idempotency and SQLite event tracking.
- [x] Route incomplete/disconnected calls with the verified patient phone into the existing unclaimed booking queue.
- [x] Surface incoming handoff bookings in Provider and Admin portals and test duplicate, invalid-auth, and claim/status behavior.
- [x] Document the hybrid call-status flow and webhook secret.

## ElevenLabs environment and failure handling audit

- [x] Load the repository `.env` from an absolute project-root path in Flask and the IVR generator.
- [x] Keep API key, voice ID, and model ID placeholders in `.env.example`; ignore `.env` and generated audio caches.
- [x] Handle missing credentials, invalid credentials, rate limits, timeouts, and unreachable-provider responses with safe fallback messages.
- [x] Verify dotenv path, cache reuse, MP3 response, and fallback behavior; document the live generation command.

## Gnani AI webhook intake hardening

- [x] Audit Gnani secret references and add the explicit development/demo bypass setting.
- [x] Require Bearer, webhook token, or HMAC-SHA256 authentication when a Gnani secret is configured; close unauthenticated intake by default.
- [x] Normalize Gnani ID, phone, transcript, language, location, preference, and incomplete-call fields through the shared SQLite booking writer.
- [x] Preserve post-commit ElevenLabs synthesis and verify fallback behavior is independent of booking persistence.
- [x] Test valid, duplicate, invalid-auth, HMAC, and Provider Portal visibility flows; record verification in `docs/updates.md`.

## Stage demo voice input resilience

- [x] Keep transcript entry usable after Web Speech permission, network, microphone, or service failures.
- [x] Add optional secured Gnani Vachana audio upload with a graceful missing-key/upstream fallback.
- [x] Route Process transcript and Request a call back through the shared booking writer for SQLite persistence and Provider Portal visibility.
- [x] Verify the transcript callback and optional audio STT proxy; record results in `docs/updates.md`.

## Multi-turn stage voice intake

- [x] Make LLM mode bypass Web Speech and use MediaRecorder/Vachana STT where available, with manual transcript fallback on HTTP LAN.
- [x] Add multilingual intake state for symptoms, patient name, contact number, location, urgency, and hospital preference; ask only for missing values.
- [x] Try primary OpenAI-compatible LLM, configured fallback, and optional Gemini endpoint without surfacing a dead extraction error.
- [x] Persist completed intake through the shared booking writer, save urgency, show the request in Provider Portal, and attempt optional post-commit TTS safely.
- [x] Test partial and complete turns, endpoint fallback retry, Provider visibility, and LLM-mode Web Speech bypass; record manual checks in `docs/updates.md`.

## Conversational AI Intake UI and API

- [x] Add SQLite-backed session turns for symptoms, patient name, phone, city, urgency, and optional facility preference.
- [x] Support transcript/audio turns with Gnani STT first and a typed-answer fallback.
- [x] Add cached ElevenLabs question playback with language-specific voice mapping and browser speech fallback.
- [x] Add editable field preview and submit to the shared booking queue and ten-minute tracker.
- [x] Verify turn progression, submit persistence, provider visibility, audio fallback, and API route registration.

## Start AI Voice Intake click regression

- [x] Align the rendered button ID and click listener, retaining a compatibility lookup.
- [x] Handle non-JSON responses and network errors with a concise manual-input fallback.
- [x] Verify all three API routes return JSON without ElevenLabs or Gemini credentials and completed requests still enter the tracker/provider queue.

## Guided voice playback

- [x] Return ElevenLabs MP3 bytes with exact MIME and no-store response headers; support language voice IDs and model default.
- [x] Return structured browser TTS fallback reasons and log only upstream status/request ID.
- [x] Speak the first intake question and replay through Blob playback with awaited play, object URL cleanup, and visible provider badges.
- [x] Verify no-key fallback, MP3 response, playback route handling, and secret-free failure logs.
