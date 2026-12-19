PulseLine — Product Requirements Document (prd.md)

Field

Detail

Product Name

PulseLine

Event / Context

Founders' House Kolkata Edition 1.0 (AIC Techno / Offbeat CCU)

Pilot Region

Pandaveswar–Asansol, West Bengal (expandable statewide)

Document Date

December 19, 2026

Status

MVP / Sprint Specification (Locked)

1. Problem Statement & Vision

Problem

Rural and underserved communities frequently delay emergency and routine medical care because they lack reliable, language-accessible information about nearby affordable hospitals, available services, and booking pathways—resulting in costly out-of-pocket bills or reliance on unverified remedies.

Vision

PulseLine delivers zero-barrier healthcare discovery and booking through a 3-language (Bengali, Hindi, English) AI voice helpline for offline callers and a dual-portal web platform for connected users, hospitals, and administrators—at ₹0 cost to patients.

2. Target Users & Personas

Rural Patient / Family Member (Offline Caller — Primary End User)

Uses a feature phone or smartphone without reliable internet.

Needs fast, empathetic voice guidance in Bengali, Hindi, or English to locate an affordable nearby hospital and request a verified slot.

Connected User (Web Portal User)

Uses a smartphone or browser to compare nearby facilities, check services, request a callback, and track booking status.

Healthcare Provider (Hospital, Doctor, Nursing Home)

Registers their facility, manages available slots/beds, manually verifies incoming requests, and clicks Verify & Claim or Reject & Pass.

Platform Administrator (Admin)

Reviews and verifies provider registrations, audits facility tiers and commission flags, and monitors call_id routing logs.

ASHA Workers (Future Roadmap Persona)

Added upon government/API approval to receive emergency pre-alerts, conduct home follow-ups, and track referrals.

3. Scope & Core Features (MVP)

3.1 User Web Portal (/)

Authentication: User registration & login.

Multilingual Toggle: Instant switching across Bengali (বাংলা), Hindi (हिंदी), and English (EN).

Emergency Helpline Banner: Prominent helpline number display with one-tap Call Now (tel:) action.

Call Request Feature: Short web modal capturing phone, language, and location for users requesting a callback.

Smart Hospital Discovery:

Filter by symptoms/needs and village/block location.

User-Controlled Tier Selection (preferred_tier): [ Any (Auto Priority) ] | [ Affordable ] | [ Government ] | [ Private ].

Default Fallback Order: If left on Auto or unspecified, rank nearest facilities strictly as:

Affordable / Charitable Hospitals

Government Hospitals

Private Hospitals

Comparison Cards & Booking: Shows tier badge, distance (km), available services, estimated fee, and booking confirmation.

Booking History: Tracks status (Pending Claim → Verified & Claimed → Completed).

Future Plan Component: Dedicated roadmap section describing ASHA Worker Integration post government access.

3.2 Provider & Admin Portal (/provider, /admin)

Provider Registration (/provider/register):

Captures Facility Name, Role (Hospital | Doctor | Nursing Home), Location/Coordinates, Contact Number, Username, and Password (hashed in DB).

Facility Type & Commission Rule (Strict):

Government: 0% commission (no commission clause displayed).

Private: Displays a 1–2% referral commission disclosure only during registration. This notice must not appear inside the ongoing daily dashboard.

Provider Dashboard (/provider/dashboard):

Summary counters (Pending Claims, Verified Today, Available Beds/Slots).

Live incoming request queue (auto-refresh every 3–5 seconds) showing: channel (AI Voice Call / Web Call Request / Web Booking), patient's real mobile number, language spoken, symptoms, urgency tag, and location.

Action buttons:

Verify & Claim: Locks the booking to this facility.

Reject & Pass: Automatically escalates/reassigns the request to the next highest-priority facility in queue.

Admin Dashboard (/admin):

Approve/reject newly registered providers.

Audit facility tiers and commission settings (0% vs 1–2%).

Monitor Gnani AI call_id webhook logs, claim times, and pass counts.

3.3 Toll-Free / Pilot Helpline & Gnani AI Voice Agent

Pilot Telephony Setup: Uses a personal mobile number configured with Conditional Call Forwarding (when busy / declined / unanswered) to a virtual DID number bound to Gnani AI (maps to a dedicated 1800 toll-free line post-KYC).

Voice Conversation Flow (bn / hi / en):

Greet caller in their chosen language.

Ask 3 concise questions: symptom/emergency, village/area location, and optional preferred tier (Affordable / Government / Private).

Suggest top matching hospital and ask: "Would you like to book this slot?" (Yes/No).

On Yes, trigger webhook POST /webhooks/gnani-call to push the request to the hospital dashboard.

Rotating Callback Number Handling: Outbound callbacks may originate from a random/pool voice number. All records must correlate via a unique call_id so the patient's real mobile number is preserved on the hospital dashboard.

4. Non-Functional Requirements

Accessibility & Readability: WCAG AA+ contrast, minimum 14px body font (15–16px preferred), 44px+ tap targets, and clean Noto Sans Bengali / Noto Sans Devanagari / Inter typography.

Reliability & Idempotency: POST /webhooks/gnani-call must enforce uniqueness on call_id to prevent duplicate bookings on webhook retries.

Security: Password hashing (Werkzeug / bcrypt), session protection, and server-side validation of provider roles and commission rates.

Demo Resilience: Include a browser-based Web Speech API + LLM backup inside the Call Request modal so live stage demos succeed even if venue telecom forwarding experiences delays.

5. Technical Architecture & Data Summary

Backend: Python (Flask) + .env configuration.

Database: SQLite (MVP) / MongoDB (scale).

Voice Engine: Gnani AI (Bengali, Hindi, English STT/TTS).

Geocoding & Distance: OpenStreetMap / Nominatim + Haversine formula.

Core Tables: users, providers, bookings, asha_workers (future).

6. Business Model & Success Metrics

Pricing Model

Patients / Callers: ₹0

Government Hospitals: 0% commission

Private Hospitals: 1–2% referral commission (sprint unit economics modeled at ~₹50 per confirmed referral, ~₹15–20 variable cost per AI call/SMS, ~₹30–35 contribution margin).

Sprint KPIs & Targets

48-Hour Action: Demo live 3-language booking flow to 2 nearby affordable/charitable hospitals and 1 local Panchayat/health desk.

7-Day Target (by Dec 26, 2026): 10 confirmed bookings and 2 onboarded partner hospitals.

Funnel Goal (Route to 100): 400 local outreach invites → 200 starts (50%) → 100 paid referrals (50%).

7. Out of Scope (MVP)

Live payment gateway integration (billing settled offline/monthly during pilot).

Automated real-time ambulance GPS tracking.

Live government HMIS/ASHA API integration (documented in the Future Plan component).