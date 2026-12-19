PulseLine — Project & Engineering Rules (rules.md)

Mandatory constraints and conventions for building, designing, and documenting PulseLine. Any developer or AI coding agent working on this repository must follow these rules strictly.

1. Branding & Identity Rules

Product Name: Always use PulseLine.

No Team Name: Do not include any team name in the UI, code comments, documentation, metadata, or pitch copy.

Pilot Framing: Label the pilot helpline honestly as mapping to a dedicated 1800 toll-free line post-KYC.

2. Core Product & Business Rules (Non-Negotiable)

Zero Patient Cost: Patients and rural callers always pay ₹0 to call, discover, and book.

Two Separate Web Portals:

User Portal (/): Registration, login, 3-language toggle, symptom/location search, hospital comparison, booking history, helpline banner, and Call Request modal.

Provider & Admin Portal (/provider, /admin): Registration & login for Hospitals, Doctors, and Nursing Homes, bed/slot management, live verification queue (Verify & Claim / Reject & Pass), and Admin approval/moderation.

3-Language Requirement: Every user-facing screen and voice prompt must support Bengali (বাংলা), Hindi (हिंदी), and English (EN).

User-Controlled Hospital Priority Ranking:

Explicit User Choice First: If the caller or web user selects affordable, government, or private, rank matching facilities by distance first.

Default Fallback: If no preference is specified, strictly rank nearest facilities in this order:

affordable (Affordable / Charitable Hospitals)

government (Government Hospitals)

private (Private Hospitals)

Registration-Only Commission Disclosure:

government: 0% commission — display no commission clause (optional green badge: "0% platform fee").

private: Display the 1–2% referral commission notice ONLY during registration (/provider/register).

Strict UI Rule: Never repeat, nag, or display the commission clause inside the provider's ongoing daily dashboard (/provider/dashboard).

Provider Credentials: Providers must set their own username and password during registration; passwords must always be hashed before storing in the database.

Future Plan Component: Always include a dedicated Roadmap: ASHA Worker Integration section/tab on the portal describing future government/API onboarding for home follow-ups and referrals.

3. Telephony & Gnani AI Rules

Voice Engine: Use Gnani AI (Bengali, Hindi, English STT/TTS). Do not make ElevenLabs a dependency.

Conditional Call Forwarding Pattern: Pilot helpline routes declined/busy/unanswered calls to the virtual DID connected to Gnani AI, leaving answered calls as normal human conversations.

Idempotency on call_id: POST /webhooks/gnani-call must enforce a UNIQUE constraint on call_id so duplicate webhook retries never create duplicate bookings.

Preserve Patient's Real Mobile Number: Outbound callbacks may originate from a rotating/random voice-pool number. Always correlate sessions via call_id and store/display the patient's real patient_phone on the Hospital Dashboard—never overwrite it with the rotating callback number.

Escalation Integrity: When a hospital clicks Reject & Pass, preserve call_id, patient_phone, symptoms, and location while reassigning assigned_provider_id to the next candidate in priority order.

4. Tech Stack & Code Quality Rules

Backend: Python (Flask) with environment variables loaded via .env (never hardcode API keys, secrets, or phone numbers—use .env.example).

Database: SQLite for MVP/sprint; keep queries parameterized to prevent SQL injection (no raw string interpolation).

Security:

Hash all passwords with Werkzeug (generate_password_hash / check_password_hash) or bcrypt.

Validate facility_type and commission_rate server-side on registration (0.0 for government, 1.0–2.0 for private).

Protect /provider/* and /admin/* routes with role-based session checks.

Demo Resilience: Maintain a browser-based Web Speech API + LLM fallback inside the Call Request flow so live stage demos push to the exact same bookings queue even if venue telecom forwarding lags.

5. UI / UX & Accessibility Rules

Contrast & Readability: Maintain WCAG AA+ contrast; minimum body font 14px (15–16px preferred).

Tap Targets: Minimum 44px height on all buttons and mobile controls.

Fonts: Load Inter (English), Noto Sans Bengali (বাংলা), and Noto Sans Devanagari (हिंदी).

Color Semantics:

Pulse Teal (#0F766E) — Primary actions & trust headers

Emergency Coral (#DC2626) — Helpline CTA & urgent tags

Affordable Green (#15803D) — affordable tier badge

Govt Blue (#1D4ED8) — government tier badge

Private Amber (#B45309) — private tier badge & registration-only commission notice