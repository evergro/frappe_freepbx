# CRM softphone without a fork

Date: 2026-11-28
Status: **In progress.** Phase 0 done.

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
| 4 | CRM's Call buttons | `freepbx.overrides.is_call_integration_enabled` reports an enabled integration so CRM shows its buttons. The bridge then calls `setMakeCall` on CRM's Pinia store `crm-global`, found through the mounted Vue app (`#app.__vue_app__`), and calls it again whenever CRM's own `CallUI.vue` calls `setMakeCall` (seen with `store.$onAction`). Hook point checked in Phase 0 on CRM 1.89.1 |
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

#### Phase 0 findings (2026-11-29)

Checked on CRM 1.89.1, commit `5e1df8ca` (`evergro/crm` `main`, which the fork branch `freepbx` sits on), with Frappe 15.124.0.

**Hook point for CRM's Call buttons.** Every **Call** button (lead and deal pages, list row actions, activity header, contact page) calls `makeCall` from the Pinia store `crm-global` (`frontend/src/stores/global.js`). `makeCall(number)` calls a closure that only `setMakeCall(fn)` can replace. CRM's own `CallUI.vue` calls `setMakeCall` with its Twilio and Exotel router once `is_call_integration_enabled` reports any integration, so with only `freepbx: true` it would send our calls to Twilio. From outside the bundle the store is reached as `document.querySelector("#app").__vue_app__.config.globalProperties.$pinia._s.get("crm-global")` (Pinia 2). Both functions are Pinia actions, so `store.$onAction` sees every `setMakeCall`. The bridge calls `setMakeCall(ours)` and calls it again after every later `setMakeCall` from CRM. Checked at runtime on `evergro.local/crm`: the store is there, `setMakeCall` swaps the target and `$onAction` reports both actions. The fork does not change `global.js` or `composables/telephony.js`, so this matches upstream.

**When the Call buttons show.** `callEnabled` in `composables/telephony.js` is true when any value in `integrations` from `crm.integrations.api.is_call_integration_enabled` is true. Our override from spec 001 already adds `freepbx`.

**Page renderer.** In Frappe v15 `PathResolver.resolve` maps the path through CRM's `website_route_rules` (`/crm/<path:app_path>` to `crm`) first, then tries hook `page_renderer` classes before `TemplatePage`. So a renderer whose `can_render` accepts the endpoint `crm` serves `/crm` and every `/crm/...` deep link, and it can render CRM's page with CRM's own `TemplatePage("crm")` and add our script. CRM's built `crm/www/crm.html` loads its app as a `type="module"` script, which runs after the document is parsed, so our classic script before `</body>` runs first and has to wait for `#app.__vue_app__`.

**What `/crm` gives a script.** No Desk: `frappe.xcall`, `frappe.show_alert` and `frappe.ui.form.make_control` are missing. CRM's page writes its boot keys on `window`, including `csrf_token`, and sets `window.__` for translation. So the CRM bundle needs its own small API caller (with `X-Frappe-CSRF-Token`), its own alert, and a plain date input for the task due date. `SoftphoneCard.vue` and `phone.js` take these as arguments or must be made to.

**Parity list for spec 011.** What the fork's `FreePBXCallUI.vue` does that specs 002 to 007 do not:

| Fork does | Ours today |
| :--- | :--- |
| Finds the caller with CRM's `get_contact_by_phone_number` and shows the CRM Lead or Deal | Shows the ERPNext party and Contact. On `/crm` it should show the CRM Lead or Deal |
| A click on the name opens the CRM Deal or Lead in `/crm` | No link to the record |
| Shows the contact's photo in the avatar | Initials only |
| Matches an unconverted **CRM Lead** on a CRM-only site | `find_parties` on a CRM-only site searches Contacts only |
| Settings page in CRM (`FreePBXSettings.vue`) | Not ported, decision 7 |

Notes (FCRM Note, spec 007), tasks (CRM Task, spec 004), ringtones, reconnect, dial rules, drag, minimise and auto close already match.

**Test site.** `evergro.local` cannot be the test site: it runs the fork, and the fork's own phone in `/crm` still starts there, because it reads the same **FreePBX Settings** and this app keeps `freepbx.api.get_sip_config` for it. Two phones would register the same extension. A second v15 bench, `~/frappe-bench-crm`, has upstream CRM 1.89.1 and this app linked from `~/frappe-bench/apps/freepbx`. Its site needs the MariaDB root password to create.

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
- 2026-11-29: Phase 0 done from CRM 1.89.1 source and a runtime check on `evergro.local/crm`. Findings above. Decision 4 now names the hook point: `setMakeCall` on the `crm-global` store, re-applied through `$onAction`, because CRM's `CallUI.vue` would otherwise route our calls to Twilio. Not yet checked on a site that runs upstream CRM: creating one needs the MariaDB root password.
