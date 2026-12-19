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
