# CRM softphone without a fork

Date: 2026-11-28
Status: **Done.**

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
| 8 | Confirm before calling in CRM | CRM's own dialog (`$dialog` on CRM's app, frappe-ui's **Dialog**), never the browser's `confirm`. Asked for on 2026-11-29 |
| 9 | Phone panel in CRM | The phone icon with the **Available** and **Away** dot from spec 006, in CRM's top header next to CRM's own header actions, opening the same panel: availability, dial pad and recent calls. Asked for on 2026-11-29 |
| 10 | A recent call in the CRM panel | Opens CRM's **Call Logs** page, because CRM has no page for one call log and the Desk form would leave `/crm` |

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

**Test site.** `evergro.local` cannot be the test site: it runs the fork, and the fork's own phone in `/crm` still starts there, because it reads the same **FreePBX Settings** and this app keeps `freepbx.api.get_sip_config` for it. Two phones would register the same extension. A second v15 bench, `~/frappe-bench-crm`, has upstream CRM 1.89.1 and this app linked from `~/frappe-bench/apps/freepbx`. Its site is `crm.localhost` (web port 8002), created 2026-11-29.

### Phase 1: the softphone on /crm

- Build: the page renderer, `crm_softphone.bundle.js` with the card, registration and incoming calls.
- Check automatically: a backend test that the rendered `/crm` HTML contains CRM's bundle and ours exactly once. Playwright: open `/crm`, the softphone registers, an incoming call from a test SIP client shows the card.
- Check by hand: on the test site with upstream CRM, call the user's extension and answer in `/crm`.

### Phase 2: CRM's Call buttons

- Build: the bridge from decision 4 and the fallback from decision 5.
- Check automatically: Playwright opens a CRM lead, clicks CRM's **Call** button and expects our card with the lead's name.
- Check by hand: call from a lead, a deal and the leads list. Each call shows on the lead's activity in CRM.

### Phase 3: CRM's confirm dialog and the phone panel

- Build: the confirm from decision 8, and `PhonePanel.vue` mounted in CRM's header (decision 9). The panel takes how to open a call (decision 10) and how to show a date from the page, like the card takes `notify`, and its Desk classes and CSS variables get CRM values in `crm_softphone_theme.bundle.css`.
- Check automatically: Vitest for the date format. Playwright on `/crm`: the phone icon shows with a green dot, the panel opens, the dial pad calls a safe number (`FREEPBX_E2E_CRM_NUMBER`), and **Make a Call** on a lead shows CRM's dialog, not the browser's.
- Check by hand: on `crm.localhost`, in light and dark theme, switch to **Away** and back, dial from the pad, call back from **Recent calls**.

## Tests

- Unit: renderer adds the script once and only on CRM paths.
- Playwright: register, incoming call, **Call** button on a lead with CRM's dialog, the phone panel. Run after every CRM upgrade.

## Out of scope

- Switching `evergro.local` off the fork (spec 011). CRM's Twilio and Exotel calling (left as CRM ships them).

## Open questions

None. Answered on 2026-11-28: After spec 011, offer Frappe a small PR for an "external call provider" hook in CRM, as a separate task.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Open question answered: After spec 011, offer Frappe a small PR for an "external call provider" hook in CRM, as a separate task.
- 2026-11-29: Phase 0 done from CRM 1.89.1 source and a runtime check on `evergro.local/crm`. Findings above. Decision 4 now names the hook point: `setMakeCall` on the `crm-global` store, re-applied through `$onAction`, because CRM's `CallUI.vue` would otherwise route our calls to Twilio. Not yet checked on a site that runs upstream CRM: creating one needs the MariaDB root password.
- 2026-11-29: Phase 0 checked on `crm.localhost` with upstream CRM 1.89.1: the same store, `setMakeCall` and `$onAction` behave as on the fork. `window.frappe` there holds only CRM's telemetry `PulseClient`.
- 2026-11-29: Phase 1 done. `freepbx/crm_page.py` (`CRMPage`, hook `page_renderer`) renders CRM's page with CRM's own `TemplatePage` and adds our CSS and script, only for a user with an extension (`freepbx.boot.has_phone`, shared with Desk's boot). `crm_softphone.bundle.js` waits for CRM's app and starts the same phone and card as Desk through the new `start_phone.js`. The server calls moved to `softphone/api.js` with a `request` function per page. The card takes `notify` and `useDeskDatePicker` as props; on `/crm` it uses the browser's date input. Checked: `test_crm_page` passes on `crm.localhost` and `evergro.local` (all 88 backend tests on `evergro.local`), Vitest 66, ruff, semgrep. Playwright `crm-softphone.spec.js` registers extension 305 with the PBX on `crm.localhost`. Desk's `wrap-up` and `phone-panel` specs pass after the refactor. Not run: the incoming-call Playwright test and the hand check (call 305 and answer in `/crm`), because they need a second extension to call from (`FREEPBX_E2E_CALLER_EXTENSION`).
- Changed from the plan: (1) Frappe's build injects a bundle's Vue styles with `frappe.dom.set_style`, which `/crm` lacks, so the renderer adds a one-line script that defines it before our bundle. (2) CSS imported from a JS bundle is removed by Frappe's build clean-up, so CRM's missing size tokens (`--text-*`, `--border-radius-*`, `--shadow-2xl`) and our alert styles are their own entry, `crm_softphone_theme.bundle.css`. CRM's theme already has the colour variables the card uses. (3) The bundle sets `window.__freepbxActive`, which makes our fork's phone skip its own registration on `evergro.local`, so the extension is not registered twice until spec 011. Until phase 2, CRM's **Call** buttons on `evergro.local` reach the fork's popup, which then says it is not connected. (4) The test bench gets a copy of this app (rsync), not a symlink, because two benches building into one `public/dist` delete each other's bundles.
- 2026-11-29: Phase 2 done. `crm/bridge.js` sets our phone with `setMakeCall` on CRM's `crm-global` store and sets it again after any other `setMakeCall` (`$onAction`). If the store is not there within 20 seconds, the console says **FreePBX: CRM call buttons not found, CRM version x** (decision 5), with the version passed by the renderer as `data-crm-version`. Checked: Vitest for the bridge (69 in all), `test_crm_page`, the new patch test, backend suites (`crm.localhost` 53, `evergro.local` 95), ruff, semgrep (one older finding in `mirror.py` left as it was). Playwright `crm-softphone.spec.js` clicks **Make a Call** on a new CRM lead whose number is `*43` (FreePBX's echo test) and sees our card with the lead's name and **CRM Lead: <id>**. By hand in a script on `crm.localhost`, with `*43`: the lead page, a lead card's **Make a Call** in the Kanban view, and a deal page each opened our card with the right lead or deal, and each call showed on that record's **Activity** tab.
- Changed from the plan: (1) On a site without ERPNext, `start_call` linked the **CRM Call Log** to nobody, so a call from a lead's button would not show on its activity. It now points the call at the CRM Lead or Deal with CRM's own `get_contact_by_phone_number` (`mirror.find_crm_party`) and returns that name for the card. (2) `is_call_integration_enabled` reports `freepbx` only for a user with an extension, or CRM would show buttons that fall through to Twilio for everyone else. (3) The bridge asks **Call x?** with the browser's confirm when **Confirm Before Calling** is on, like Desk's call icons; `data-model.md` says the setting covers call icons. (4) The list view's phone icon in CRM is a label, not a button. CRM's list-level **Make a Call** is in the Kanban card menu. (5) The patch `remove_crm_freepbx_medium` removes our **FreePBX** option on **CRM Telephony Agent** `default_medium` and stops `install.py` adding it. Saved values are cleared only where CRM no longer lists the option: our fork lists it itself, so `evergro.local` keeps it until spec 011. (6) Two Call Log tests named **Call Log** directly and failed on a CRM-only site; they now use `get_call_doctype()`.
- Not checked: the incoming-call Playwright test and answering a real incoming call in `/crm` by hand (both need a second extension to call from), and CRM's **Call** buttons on `evergro.local` with the fork, since no user there has both a password I know and an extension.
- 2026-11-29: Phase 3 done, after the user found the browser's own confirm box on CRM's **Make a Call** and asked for the phone icon in CRM's header. The confirm is CRM's `$dialog` with **Cancel** and **Call**. CRM puts it on `window` only in development builds, so the bridge takes it from CRM's app (`config.globalProperties.$dialog`). `PhonePanel.vue` now takes `openCall`, `formatDate` and `useDeskIcon`, and `crm/phone_panel.js` mounts it after CRM's `#app-header`, putting it back when CRM draws its layout again. `crm_softphone_theme.bundle.css` gives the panel's Desk variable names CRM's theme values (`--surface-*`, `--ink-*`, `--outline-*`), and its **Call** button CRM's solid button colours. Checked: Vitest 73 (new `format_date` tests), ruff, semgrep, `test_crm_page`. Playwright on `crm.localhost`: **Make a Call** fails on any browser dialog and confirms in CRM's dialog; the header panel shows a green dot and dials `*43`. Desk's phone-panel and wrap-up specs still pass (the phone-panel test failed once when run in parallel with wrap-up as the same user, and passed in two reruns). By hand in a script: **Away** turns the CRM dot amber and **Available** green through the PBX, the icon stays after a reload and after CRM route changes, and the panel follows CRM's light and dark theme.
- Changed from the plan: CRM's list view has no top navbar like Desk, so the icon sits at the right of CRM's page header. CRM's mobile layout has no `#app-header`, so the icon is not shown there.
