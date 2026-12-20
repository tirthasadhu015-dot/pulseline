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
