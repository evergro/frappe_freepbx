# Desk softphone

Date: 2026-11-28
Status: **Done** (2026-11-28).

## Problem

The softphone exists only inside the CRM fork (`FreePBXCallUI.vue`). Staff working in ERPNext Desk cannot call a customer or supplier, and cannot answer a call, without opening CRM.

## Goal

- A user with a **FreePBX Telephony Agent** record opens `/app`, and the browser registers their extension.
- They click the call icon next to any phone number in Desk and the call starts in a softphone card at the bottom right.
- An incoming call shows the card with the caller's name, for example **Sales: Thabo Nkosi**, and **Decline** and **Answer**.
- Every call writes an ERPNext **Call Log** linked to the person, with the user in `employee_user_id`.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the code lives | `freepbx/public/js/softphone/` holds the SIP.js user agent, the call state machine (`idle`, `incoming`, `active`, `wrap`) and the ringtones, with no Desk or CRM code. `freepbx/public/js/desk/` draws the card. Spec 008 reuses the core on `/crm` |
| 2 | Port, not rewrite | Port the logic from the fork's `FreePBXCallUI.vue` and `freepbxTones.js` (commit `c407d394` on `evergro/crm` branch `freepbx`) into plain JS modules. Keep what already works: registration, ringing tones, the number cleaning rules |
| 2a | Everything lives here | Each thing the fork's phone does is rebuilt in this app, not borrowed from the fork (decided 2026-11-28): registration and reconnect, dial string rules, ringtones, the popup with drag and a small minimised view, **Accept** and **Reject**, caller lookup (our `find_parties`, not CRM's `get_contact_by_phone_number`), mute, timer, notes and tasks (spec 004, our own methods instead of CRM's `add_note_to_call_log` and `add_task_to_call_log`), the SIP result to status map (`outcome()`), and **Open lead or deal** (opens the matched record in whichever UI the user is in) |
| 3 | UI library | The card is a small Vue 3 component mounted on `document.body`, using Frappe's own CSS variables so it follows the Desk light and dark theme. No colour is hard-coded |
| 4 | Loading | `app_include_js = "softphone.bundle.js"`. The bundle does nothing until `get_sip_config` says `configured: true`, so users without an extension pay one request |
| 5 | Click to call | Set `frappe.phone_call.handler` so ERPNext's own phone field icon calls our softphone. Without ERPNext there is no icon, and the dialer in the phone panel (006) is the way in |
| 6 | One tab | The first tab registers. Other tabs see the lock in `localStorage` and show **Phone is open in another tab** with a **Use here** button, so the extension does not register twice |
| 7 | Call record | `freepbx.services.call_log` writes **Call Log** when ERPNext is installed, else **CRM Call Log**. The status only moves forward (the `STATUS_RANK` rule in today's `api.py`). Times come from the server clock. **Call Log** has no `Initiated` status, so an outgoing call starts as **Queued** there |
| 8 | Matching | `freepbx.services.numbers.get_match_key(number)` keeps the last `match_digits` digits. `freepbx.services.parties.find_parties(number)` returns the Contact, Lead, Customer and Supplier with that key. The card shows the matched Contact's name and, under it, the Customer, Supplier or Lead it belongs to with its ID, for example **Customer: CUST-00042** (decided 2026-11-28). It does not say how the number matched (decided 2026-11-28: users do not need to know) |
| 9 | Caller name | Use the PBX caller ID name prefix (for example `Sales:` from a ring group) and replace the number after it with the matched name |
| 10 | Customer and Supplier | Their `mobile_no` is a **Read Only** field fetched from the primary contact, so ERPNext never adds its call icon (phase 0). `public/js/desk/mobile_call_button.js` (`doctype_js`) adds the same icon next to it and calls `frappe.phone_call.handler`. No custom field and no property setter (decided 2026-11-28, phase 2) |
| 11 | Who loads the phone | `boot_session` sets `frappe.boot.freepbx_has_phone` (FreePBX enabled and an enabled agent). Only then does the loader set the handler, ask `get_sip_config` and load `phone.bundle.js`. Everyone else sends no request |
| 12 | `tel:` links | Every `tel:` link in Desk calls through the softphone: a click is caught before the browser follows it. **Confirm Before Calling** on **FreePBX Settings** (default on) asks **Call …?** first, for links and call icons alike (decided 2026-11-28) |
| 13 | Look | The card copies the CRM fork's popup instead of the mockup's green card: dark, 240 px, draggable, a 96 px avatar that pulses while ringing, **Accept** and **Reject**, **Cancel** while dialing, round mute and hang up during the call, and a minimised bar. Colours are Desk's grey, green and red variables, the same in light and dark (decided 2026-11-28) |
| 14 | Microphone | The mute button mutes the track we send. When the browser mutes or ends the microphone, the button turns red with **Your microphone stopped**; clicking it asks for the microphone again and swaps the track in with `replaceTrack`, without renegotiating |

## Data

Writes **Call Log**. Reads **FreePBX Telephony Agent**, **FreePBX Settings**, Contact, Lead, Customer, Supplier. Adds `match_digits` to **FreePBX Settings**.

## Phases

### Phase 0: check the site

- Confirm creating an incoming **Call Log** with `medium = 305` shows no ERPNext popup (no Employee has that number).
- Confirm ERPNext's phone field icon appears on **Customer** > **Mobile No** once `frappe.phone_call.handler` is set in the console.
- Record which SIP.js version the fork uses, and whether it is bundled or loaded from a CDN.

Results on 2026-11-28:

| Check | Found |
| :--- | :--- |
| Incoming **Call Log** with `medium = 305` | No popup. The popup needs a **Communication Medium** named after `medium` with a timeslot (none exist) and an **Employee** whose `cell_number` contains the `to` number (none). In developer mode ERPNext adds a "Scheduled Employees" comment to every incoming **Call Log**. Production is not in developer mode |
| ERPNext phone icon | `erpnext/public/js/telephony.js` adds it when a field is drawn, and only if `frappe.phone_call.handler` is already set, so our bundle sets it at page load. Only fields with the `Phone` option get it: **Lead** `mobile_no`, `phone`, `whatsapp_no`; **Contact** `phone`, `mobile_no` and each **Contact Phone** row. **Customer** and **Supplier** have no `Phone` field: their `mobile_no` is a **Read Only** field fetched from the primary contact, so no icon shows there |
| SIP.js | Version `0.21.2`, bundled from npm by the fork's Vite build (`crm/frontend/package.json`), not a CDN |
| Vue in Desk bundles | Frappe's esbuild resolves imports from every app's `node_modules`, so our bundle uses Frappe's Vue `3.3.9`. Only `sip.js` is a new dependency |
| UI kit | frappe-ui needs Tailwind and its own build, which Desk bundles do not have. Decision 3 stands: a small Vue component on Desk's CSS variables |

### Phase 1: register and call an extension

- Build: the softphone core, `softphone.bundle.js`, the card in its `active` state with a timer and **Hang up**, `get_sip_config` from the new path, `start_call` and `update_call` writing **Call Log**.
- Check automatically: Vitest on the state machine (no going back from `Completed`) and on number cleaning (`+27 82 555 0142` dials `0825550142`). Backend tests on `start_call` and `update_call` permissions: a user who was not on the call gets `PermissionError`.
- Check by hand: as the user with extension 305, open `/app`, run `freepbx.softphone.call("302")` in the console. Extension 302 rings, the card shows the timer, hang up, and a **Call Log** shows status **Completed** and a duration.

### Phase 2: click to call a customer

- Build: `frappe.phone_call.handler`, matching on the last 9 digits, links on the **Call Log**.
- Check automatically: a test that `find_parties("+27825550142")` finds a Customer whose contact has `082 555 0142`. Playwright: open a Customer, click the call icon, the card opens with the customer's name.
- Check by hand: call a test customer's mobile. The **Call Log** links to the Customer and its Contact, and shows on the Customer's timeline.

### Phase 3: answer an incoming call

- Build: the `incoming` state with **Decline** and **Answer**, ringtone, caller name from decision 9.
- Check automatically: Playwright with a second SIP.js client calling 305. **Answer** moves the card to `active`, **Decline** writes status **Canceled**, and a call nobody answers before the PBX stops ringing writes **No Answer**.
- Check by hand: call 305 from a desk phone. The card shows the caller's name, rings, and answering gives two-way audio.

## Tests

- Unit: number cleaning, match key, status order, permissions on every call log method.
- Playwright: outgoing call from a Customer, incoming answered, incoming declined. Skipped when `FREEPBX_E2E_WSS` is not set.

## Out of scope

- Mute, hold, keypad, notes and the after-call screen (spec 004).
- Transfer (spec 005). The navbar phone panel (spec 006). CRM (spec 008).

## Open questions

None. Answered on 2026-11-28: Only the tab that holds the phone rings (decision 6).

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Review fixes: checked Call Log, CRM Call Log and ERPNext facts on evergro.local and corrected the spec to match (see data-model.md).
- 2026-11-28: Open question answered: Only the tab that holds the phone rings (decision 6).
- 2026-11-28: Phase 0 done. Differs from plan: Customer and Supplier have no phone field that gets ERPNext's call icon. Phase 2 decides how to call from them.
- 2026-11-28: Phase 1 done. `freepbx/services/call_log.py` writes **Call Log** (or **CRM Call Log** without ERPNext). `start_call` and `update_call` in `freepbx/api/call_log.py`. The fork's `create_call_log` and `update_call_log` go through the same service and still write **CRM Call Log**. Softphone core in `public/js/softphone/` (`phone.js`, `status.js`, `numbers.js`, `tones.js` ported from the fork), the card in `public/js/desk/SoftphoneCard.vue`. 9 backend tests and 8 Vitest tests pass. Checked in the browser without the PBX: a user without an extension loads only the loader, and the card shows **On call**, the number, the timer and **Hang up** in light and dark. Differs from plan: (a) the bundle is split: `softphone.bundle.js` (under 1 KB, every Desk page) asks `get_sip_config` and only then loads `phone.bundle.js` (SIP.js and Vue, about 680 KB unminified), so decision 4's "one request" holds for size too; (b) **FreePBX Agent** gets read on **Call Log** in `after_migrate` (`data-model.md` listed it under 001, but it was not built there); (c) the one-tab lock (decision 6) moves to phase 3, where only one tab must ring; (d) after a call ends the card shows the result for 3 seconds and closes, because the after-call screen is spec 004. Not done by hand: a real call to 302 (needs your extension and a microphone; a fake extension against the real PBX could get this server banned).
- 2026-11-28: Phase 2 done. `match_digits` on **FreePBX Settings** (default 9), `services/numbers.py`, `services/parties.py` (`find_parties` on Contact and Contact Phone, Lead, Customer, Supplier, plus the Customers and Suppliers linked to a matched Contact, compared with `regexp_replace` on digits only). `start_call` links every match on the **Call Log** and returns the first. The card shows the name and **Matched … on the last 9 digits of …**. 5 backend tests on matching, and the Playwright test `tests/e2e/click-to-call.spec.js` (the icon test passes here; the call test needs `FREEPBX_E2E_WSS`). Checked in the browser with a demo customer: the icon shows on Customer **Mobile No** and on Contact, a click passes the number, the **Call Log** links the Customer and its Contact, and it shows on the Customer timeline. Differs from plan: decisions 10 and 11 added; `start_call` now returns `{name, match, match_digits}`. Not done by hand: a real call to a test customer (needs the PBX).
- 2026-11-28: Phase 3 done. The `incoming` phase with ringtone, **Decline** and **Answer**, a second caller gets 486 busy. `caller.js` builds the caller line (decision 9). The one-tab lock (decision 6) in `tab_lock.js`, with **Phone is open in another tab** and **Use here**. 15 Vitest tests, and `tests/e2e/incoming-call.spec.js` with a second SIP.js page as the caller (answer, decline writes **Canceled**, no answer writes **No Answer**), skipped without `FREEPBX_E2E_WSS` and a second extension. Checked in the browser without the PBX: the lock moves between two tabs with **Use here** and comes back when the holder tab closes; the incoming card in light and dark; the far-end page loads SIP.js. Differs from plan: the tab lock counts a holder as gone after 75 seconds without a heartbeat, because browsers run background tab timers at most once a minute; the CRM fork does not share the lock until spec 008; Chromium in Playwright treats the dev site as a secure origin so the microphone works over http.
- Still to check by hand, with the PBX: (1) from `/app`, `freepbx.softphone.call("302")` rings 302 and the **Call Log** ends **Completed** with a duration; (2) the call icon on a test customer's **Mobile No** rings their phone, and the **Call Log** links the Customer and Contact; (3) a call to 305 from a desk phone rings the card, shows the caller and gives two-way audio after **Answer**. Or run `yarn e2e` with the variables in `tests/e2e/README.md`.
- 2026-11-28: Reported on a real call: the other side cannot hear us, we hear them and the ringing. Our call code matches the fork's line for line, so the cause is not yet known. Added `softphone/audio_check.js`: 5 seconds after a call connects it logs `FreePBX: audio check` (microphone track, media direction, both SDP directions, packets sent and received, ICE candidate pair) and warns with the reason when audio is not going out. Also `freepbx.softphone.checkAudio()`. Next: read that report from a real call, then fix the root cause. Still to do from the same request: `tel:` links call through the softphone (optionally after a confirm), and the card styled like the CRM fork's phone.
- 2026-11-28: The user found the cause of the one-way audio: the microphone was muted when the call started and could not be unmuted. Our code never mutes it and SIP.js never calls `enableSenderTracks`, so the browser muted the capture track, and the card had no mute button. Fixed by decision 14 (mute button, red when the browser stopped the microphone, a click asks for it again). Also decision 12 (`tel:` links, with a confirm) and decision 13 (the CRM look). 24 Vitest tests, including the microphone with a fake sender. Checked in the browser: a `tel:` link opens **Call …?** and does not leave the page; the card in each state and the minimised bar. Differs from plan: the `set_confirm_before_calling` patch reads `Singles` directly, because `get_single_value` gives 0 for a missing Check.
- 2026-11-28: Checked by the user on a real call: calling, hearing both ways, `tel:` links and the CRM look work. Done.
- 2026-11-28: The card no longer shows **Matched on the last 9 digits**: the user decided staff do not need to know how a number matched. The name still shows.
- 2026-11-28: `start_call` returns `contact` and `party` instead of `match`. The card shows the contact's name, then **Customer:**, **Supplier:** or **Lead:** with the document ID, so staff know who is calling and from where. ERPNext gives every Lead its own Contact, so a Lead shows its person and **Lead: CRM-LEAD-…**. Also deleted 4 test Customers and Contacts that earlier test runs had left on `evergro.local` (created 17:09 to 17:13, while `match_digits` was being added; later runs roll back cleanly).
