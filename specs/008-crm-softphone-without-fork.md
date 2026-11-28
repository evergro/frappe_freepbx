# CRM softphone without a fork

Date: 2026-11-28
Status: **Draft.**

## Problem

The FreePBX softphone in CRM is about 1,500 lines changed inside our fork of `frappe/crm` (branch `freepbx`). Every CRM upgrade means rebasing the fork and rebuilding, and a mistake there breaks the whole CRM.

## Goal

- Upstream Frappe CRM, with no file changed, shows our softphone on `/crm`.
- CRM's own **Call** buttons on leads, deals and lists start a FreePBX call in our softphone.
- Incoming calls ring in `/crm` the same way as in Desk.
- A Playwright test fails as soon as a CRM upgrade breaks this.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | How the script gets in | A `page_renderer` hook in this app answers the paths `crm` and `crm/*`. It renders CRM's own page (`crm.www.crm.get_context` and its built `crm.html`) and adds one `<script>` for `crm_softphone.bundle.js` before `</body>`. Decided 2026-11-28 |
| 2 | Same core | The bundle reuses `freepbx/public/js/softphone/` from spec 002. Only the mount and the button bridge are CRM specific |
| 3 | Look | The card uses CRM's `frappe-ui` CSS variables, so it matches CRM's light and dark themes |
| 4 | CRM's Call buttons | `freepbx.overrides.is_call_integration_enabled` reports an enabled integration so CRM shows its buttons. The bridge then replaces CRM's `makeCall` in the global store at runtime, found through the mounted Vue app (`#app.__vue_app__`). Phase 0 finds the exact hook point on the CRM version we run |
| 5 | If the hook point is gone | The bridge logs one clear console error (**FreePBX: CRM call buttons not found, CRM version x**) and the softphone still works from its own dial pad. The Playwright test fails |
| 6 | Call record | Same as Desk: **Call Log**, mirrored to **CRM Call Log** (spec 007). On a CRM-only site, **CRM Call Log** directly |
| 7 | Settings UI | Settings stay in Desk (**FreePBX Settings**, **FreePBX Telephony Agent**). The fork's `FreePBXSettings.vue` is not ported |

## Data

No new data. Removes the `FreePBX` option on **CRM Telephony Agent** `default_medium` at the end (see `data-model.md`).

## Phases

### Phase 0: check CRM

- On a bench with upstream `frappe/crm` at the version we will run (a test site, not `evergro.local`), find how `makeCall` is reached from the mounted app and record it here with the CRM commit.
- Confirm a `page_renderer` for `crm` takes over from CRM's own `www/crm.html`, and that `/crm/leads/<name>` refreshes correctly.
- List what the fork's `FreePBXCallUI.vue` does that spec 002 to 006 do not (the parity list for spec 011).

### Phase 1: the softphone on /crm

- Build: the page renderer, `crm_softphone.bundle.js` with the card, registration and incoming calls.
- Check automatically: a backend test that the rendered `/crm` HTML contains CRM's bundle and ours exactly once. Playwright: open `/crm`, the softphone registers, an incoming call from a test SIP client shows the card.
- Check by hand: on the test site with upstream CRM, call the user's extension and answer in `/crm`.

### Phase 2: CRM's Call buttons

- Build: the bridge from decision 4 and the fallback from decision 5.
- Check automatically: Playwright opens a CRM lead, clicks CRM's **Call** button and expects our card with the lead's name.
- Check by hand: call from a lead, a deal and the leads list. Each call shows on the lead's activity in CRM.

## Tests

- Unit: renderer adds the script once and only on CRM paths.
- Playwright: register, incoming call, **Call** button on a lead. Run after every CRM upgrade.

## Out of scope

- Switching `evergro.local` off the fork (spec 011). CRM's Twilio and Exotel calling (left as CRM ships them).

## Open questions

None. Answered on 2026-11-28: After spec 011, offer Frappe a small PR for an "external call provider" hook in CRM, as a separate task.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Open question answered: After spec 011, offer Frappe a small PR for an "external call provider" hook in CRM, as a separate task.
