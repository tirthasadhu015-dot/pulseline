PulseLine — UI/UX & Design System (design.md)

1. Design Philosophy

Project: PulseLine

Primary Principle: Zero-Friction, High-Trust Healthcare. Designed for both rural families on low-end smartphones/feature phones and busy hospital reception desks handling emergency intake.

Visual Tone: Calm, trustworthy, clinical yet warm — avoiding overwhelming medical jargon or cluttered dashboards.

Accessibility First: Large tap targets, high color contrast (WCAG AA+), instant 3-language toggle (বাংলা | हिंदी | English), and clear numeric phone cues for offline callers.

2. Visual Identity & Design Tokens

Color Palette

Token

Hex

Usage

Pulse Teal (Primary)

#0F766E

Primary buttons, active navigation, trust headers

Calm Mint (Soft Tint)

#F0FDFA

Page backgrounds, subtle callout cards

Emergency Coral (Action)

#DC2626

Toll-free helpline CTA, urgent symptom badges

Affordable Green

#15803D

Affordable / Charitable hospital tier badge

Govt Blue

#1D4ED8

Government hospital tier badge (0% commission)

Private Amber

#B45309

Private hospital tier badge

Slate Ink (Text)

#0F172A

Primary headings & readable body text

Muted Gray

#64748B

Secondary labels, timestamps, helper text

Surface White

#FFFFFF

Cards, forms, modals, dashboard tables

Border Light

#E2E8F0

Dividers, input outlines

Typography

English: Inter / system sans-serif (clean, legible on small Android screens).

Bengali (বাংলা): Noto Sans Bengali (fallback: system Bengali font).

Hindi (हिंदी): Noto Sans Devanagari (fallback: system Devanagari font).

Hierarchy:

Page Heading: 24px–28px, Bold

Card Title / Hospital Name: 18px, SemiBold

Body / Instructions: 15px–16px, Regular (minimum 14px for mobile readability)

Helpline Number Display: 22px–26px, Bold, monospace-aligned

Layout & Spacing

Mobile-first single-column layout (max-width: 480px–640px for User Portal cards; fluid desktop grid for Provider/Admin Dashboards).

Generous padding (16px–24px), rounded corners (12px cards, 8px inputs/buttons), minimum button height 44px for thumb-friendly tapping.

3. Portal Layouts & Key Screens

A. User Web Portal (/)

Top Bar (Sticky):

PulseLine logo + crisp pulse-icon mark.

Instant Language Switcher Pill: [ বাংলা | हिंदी | EN ] (persists selection in session/localStorage).

Login / Profile button.

Hero / Emergency Action Card:

Prominent Toll-Free / Pilot Helpline banner in Emergency Coral (#DC2626) with one-tap Call Now (tel:) button.

Subtle helper caption: "No internet needed? Dial our 3-language AI helpline directly."

Secondary CTA: Request a Callback (opens short modal asking Phone, Language, Location).

Smart Hospital Discovery Section:

Search inputs: Symptom / Need (quick-tap chips like Fever, Injury, Maternity, Chest Pain) + Location / Village.

Optional Tier Selector (preferred_tier):

Radio/chip pills: [ Any (Auto Priority) ] [ Affordable ] [ Government ] [ Private ].

Helper text: "Leave on Auto to show Affordable → Government → Private first."

Hospital Comparison Cards:

Displays Tier Badge (Affordable / Government / Private), Distance (km), Available Services, Estimated Fee, and Confirm Booking button.

User Dashboard / Booking History:

Status tracker pill: Pending Claim → Verified & Claimed → Help Dispatched / Completed.

Future Plan Component ("Roadmap: ASHA Worker Integration"):

Clean, subtle card at the bottom of the portal explaining how ASHA workers will receive emergency pre-alerts and handle home follow-ups once government access is granted.

B. Provider Registration & Dashboard (/provider)

Registration Screen (/provider/register):

Fields: Facility Name, Role (Hospital | Doctor | Nursing Home), Location / Coordinates, Contact Number, Username, Password.

Facility Type Selector: [ Affordable ] [ Government ] [ Private ].

Dynamic Commission Notice (Registration Only):

Selecting Government → Displays no commission clause (shows subtle green badge: "0% platform fee for Government facilities").

Selecting Private → Dynamically reveals an amber info box: "Referral Commission Notice: A 1–2% referral commission applies to confirmed patients routed through PulseLine."

Important Rule: Once registered, this commission notice is never repeated inside the provider's daily dashboard.

Provider Dashboard (/provider/dashboard):

Top summary row: Pending Claims, Verified Today, Available Beds/Slots.

Live Incoming Request Queue (Auto-refresh every 3–5 seconds):

Each card shows:

Channel badge (AI Voice Call / Web Call Request / Web Booking)

Patient's Real Mobile Number (with one-tap call link)

Language spoken (BN / HI / EN)

Symptoms, Urgency tag, and Location

Two clear action buttons:

Verify & Claim (Teal #0F766E) — locks booking to this facility.

Reject & Pass (Outlined Slate) — forwards the request to the next hospital in priority order.

C. Admin Dashboard (/admin)

Facility Approval Queue: Review new registrations, verify authenticity, and approve/reject providers.

Tier & Commission Audit Table: Internal view showing facility_name, facility_type, commission_rate (0% vs 1–2%), and verified status.

Call & Routing Monitor: View call_id logs from Gnani AI, claim times, and pass/escalation counts.

4. Voice UX Flow (Gnani AI Call Experience)

Step 1 — Greeting & Language Lock: Warm, short greeting in Bengali, Hindi, or English confirming the caller reached PulseLine.

Step 2 — 3 Short Questions Only:

"What is the medical emergency or symptom?"

"Which village or area are you calling from?"

(Optional) "Do you prefer an Affordable, Government, or Private hospital?" (If skipped/unclear → default order: Affordable → Government → Private).

Step 3 — Match & Confirmation: Read back the top matching hospital name, distance, and ask: "Would you like to book this slot?"

Step 4 — Handoff: On "Yes", confirm their real mobile number has been sent to the hospital dashboard and they will receive a verification callback shortly.

5. Responsive & Demo Resilience States

Empty State: Friendly illustration + "No pending requests right now — new AI calls will appear here automatically."

Error / Fallback State: If venue call-forwarding has carrier delay during a live pitch, surface a sleek Browser Voice Demo button inside the Call Request modal using the same visual flow and pushing directly to the Provider Dashboard.

Loading State: Skeleton cards for hospital discovery and a pulsing teal indicator on the live Provider queue.