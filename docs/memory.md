PulseLine — Project Memory (memory.md)

Single source of truth for PulseLine context, locked decisions, and constraints. Load this file into any future coding or design session so requirements stay consistent.

1. Project Identity

Product Name: PulseLine (do not include the team name in docs or UI)

Event / Context: Founders' House Kolkata Edition 1.0 (AIC Techno / Offbeat CCU)

Problem Statement: Affordable Healthcare Access for Underserved Communities — discover affordable nearby healthcare, compare available services, and navigate appointments, referrals, and follow-ups.

Target Region (Pilot): Rural & underserved communities around Pandaveswar–Asansol, West Bengal (expandable statewide).

Date Logged: December 19, 2026

2. Core Features (Locked)

Two Separate Web Portals

User Portal (/): Registration & login, 3-language toggle, symptom/location search, hospital comparison, booking history, prominent helpline display, and Call Request button (for web-enabled users requesting a callback).

Provider & Admin Portal (/provider, /admin): Registration & login for Hospitals, Doctors, and Nursing Homes, bed/slot management, live incoming request queue (Verify & Claim / Reject & Pass), and Admin approval/verification.

3-Language Support

Full support for Bengali (বাংলা), Hindi (हिंदी), and English (EN) across both voice and web flows to remove language barriers.

Toll-Free / Pilot Helpline + Gnani AI Voice Agent

Unique helpline number (not an existing government helpline).

Pilot telephony setup: Uses a personal mobile number with Conditional Call Forwarding (when busy / declined / unanswered) pointing to a virtual DID number connected to Gnani AI. Normal answered calls stay human; declined/unanswered calls go to Gnani AI.

Voice flow: Collects symptoms, location, optional preferred_tier, and final seat_confirmed (Yes/No).

Rotating/random callback number rule: Outbound callbacks may use a random/pool voice number, so session correlation relies on a unique call_id — the patient's real mobile number must always be preserved on the hospital dashboard.

User-Controlled Hospital Priority Ranking

User choice first: Callers and web users can explicitly pick Affordable, Government, or Private.

Default fallback: If no preference is selected, automatically rank nearest facilities in this strict order:

Affordable / Charitable Hospitals

Government Hospitals

Private Hospitals

Escalation: If a hospital clicks Reject & Pass, reassign the request to the next highest-priority facility in queue while preserving call_id and patient_phone.

Provider Registration & Commission Rules

Providers set their own username & password during registration (stored hashed in DB).

Government hospitals: 0% commission (no commission clause shown).

Private hospitals / nursing homes: Show a 1–2% referral commission disclosure only during registration (never repeated inside daily dashboards).

Future Plan Component

Dedicated roadmap tab/section on the website documenting ASHA Worker Integration once government/API access is granted (emergency pre-alerts, home first-aid follow-ups, referral tracking).

3. Tech Stack & Demo Resilience

Backend: Python (Flask) + .env configuration

Database: SQLite (MVP/sprint) or MongoDB (production)

Voice AI: Gnani AI (Bengali, Hindi, English STT/TTS) — ElevenLabs is not required

Geocoding & Distance: OpenStreetMap / Nominatim + Haversine formula

Stage Demo Fallback: Browser Web Speech API + LLM backup inside the Call Request flow pushing to the same Provider Dashboard queue in case of venue network/call-forwarding delay.

4. Key API & Data Rules

Webhook Endpoint: POST /webhooks/gnani-call (must be idempotent on call_id).

Core Tables: users, providers, bookings, asha_workers (future).

Booking Statuses: pending_claim → claimed | passed → completed.

5. Business Model & GTM Snapshot

Patients / Callers: ₹0 (completely free to call, discover, and book).

Government Hospitals: 0% commission.

Private Hospitals: 1–2% referral commission (modeled in sprint GTM math at ~₹50 per confirmed referral; ~₹15–20 variable cost per AI call/SMS; ~₹30–35 contribution margin).

Sprint Target: Reach 400 invites via local bodies (Gram Panchayats, PHCs, affordable hospitals) → 200 starts → 100 paid referrals; 7-day check-in target: 10 confirmed bookings & 2 hospital partners by December 26, 2026.

6. Related Docs

architecture.md — System topology, telephony flow, Flask routes, DB schema, repository layout.

design.md — Color tokens, multilingual typography, portal layouts, voice UX script, and resilience states.