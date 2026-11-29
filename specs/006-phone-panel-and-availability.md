# Phone panel and availability

Date: 2026-11-28
Status: **Done** (2026-11-29).

## Problem

Staff cannot tell whether their phone is connected, cannot stop calls ringing while they are busy with something else, and cannot dial a number that is not on a record.

## Goal

- A phone icon in the Desk navbar shows a green dot when registered and **Available**, amber when **Away**, and grey when not connected.
- Clicking it opens the **Phone** panel: **Available** and **Away**, a dial pad to call any number, and the last five calls with **No outcome** marked.
- **Away** users are not rung.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Away is DND | **Away** is FreePBX Do Not Disturb, and the user turns it on and off from Frappe (decided 2026-11-28). Picking **Away** dials `dnd_on_code` (`*78`, **DND Activate**), picking **Available** dials `dnd_off_code` (`*79`, **DND Deactivate**), so a desk phone on the same extension stops ringing too |
| 1a | DND set outside Frappe | When DND is turned on or off on a desk phone, Frappe follows. The browser subscribes to the extension's DND hint on the PBX (SIP SUBSCRIBE, FreePBX "DND hints"), so the dot changes within seconds. If Phase 0 finds the hint is not available, the CDR sync (009) reads `*78`, `*79` and `*76` (toggle) calls from that extension instead, within 5 minutes |
| 1b | Closing and logging in | **Away** stays on when the tab or browser is closed, because DND lives on the PBX. A new Frappe login, and the first time the softphone connects each day, set the user back to **Available** (decided 2026-11-28), so someone who stays logged in all week does not stay **Away**. An `on_login` hook clears `availability_reset_on` on **FreePBX Telephony Agent**. `get_sip_config` answers `reset_availability: true` when `availability_reset_on` is not today, and sets it to today. The softphone then dials `dnd_off_code` once it registers |
| 2 | Where it is stored | `availability` on **FreePBX Telephony Agent**, written only from the PBX's answer, so Frappe never says **Available** while the PBX has DND on. Transfer targets (005) and other tabs read it |
| 3 | Icon | Added to the navbar by the Desk bundle, next to the notifications bell, using Frappe's icon set |
| 4 | Recent calls | `freepbx.api.call_log.get_my_recent_calls(limit=5)` for the session user only |
| 5 | Dial pad | Any number typed is cleaned by the dialing rules in **FreePBX Settings** before it is dialed |
| 6 | No outcome | Marked on a **Completed** **Call Log** with no **Type Of Call** only. A missed or unanswered call never gets the after-call screen, so it never has an outcome to miss. **CRM Call Log** has no outcome, so nothing is marked there (phase 1) |
| 7 | Panel look | The panel follows the mockup's dropdown and Desk's own light and dark colours (`--fg-color`, `--border-color`), not the dark softphone card, because it is part of the navbar. Its parts: the extension and availability, a number box with a dial pad and **Call**, then **Recent calls**. A row opens its **Call Log**, and a phone icon calls the number again (phase 1) |
| 8 | Dot state | The dot is worked out in one place, `softphone/availability.js`: grey when this tab's phone is not registered or another tab holds it, else amber for **Away** and green for **Available**. `get_sip_config` now returns `availability` so the dot is right from the first load (phase 1) |
| 9 | The DND code call | `dialFeatureCode` in `softphone/availability.js` calls the code on its own SIP session, never the card's, so it is never shown or logged. The PBX answers, sets DND after a second, plays its message and hangs up; the change counts only once the PBX has ended a call it answered. After 10 s the phone hangs up itself, and with no answer in 15 s it cancels. The remote audio is not played (phase 2) |
| 10 | When the switch is off | While the phone is not connected, another tab holds it, a call is on, or a code call is under way. Changing availability during a call is refused with **Finish the call first.** (phase 2) |
| 11 | Daily reset in one tab | The reset is taken by `get_sip_config`, which every Desk tab calls on load. A second tab opened the next day, while the first still holds the phone, takes the reset without dialing. Accepted: the holding tab connected the day before, so it would not reset anyway; the user can pick **Available** in the panel (phase 2) |
| 12 | Following DND (phase 3) | With the `donotdisturb` module on, FreePBX has the hint `_*76X.@ext-dnd-hints` => `Custom:DEVDND<ext>`, busy while DND is on. `softphone/dnd_watch.js` subscribes to `sip:*76<ext>@<domain>` for the `dialog` event (`Accept: application/dialog-info+xml`, 600 s, refreshed by SIP.js) on every registration, and stops on logout. A `confirmed` dialog is **Away**, anything else **Available**. Each change is the PBX's own state, so it is saved through `set_availability` like a panel change (decision 2). A change the panel is making is skipped, as `setAvailability` saves it. Only the tab that holds the phone subscribes |
| 13 | Toggle code | The hint prefix is the DND toggle code, so it is a setting, **DND Toggle Code** (default `*76`), not hard-coded. It is never dialed |

## Data

Writes `availability` and `availability_reset_on` on **FreePBX Telephony Agent**. Adds `dnd_on_code` and `dnd_off_code` (Data, defaults `*78`, `*79`) to **FreePBX Settings**. Listed in `data-model.md`.

## Phases

### Phase 0: check the PBX

- Confirm the DND feature codes on our FreePBX and that they work from a WebRTC extension, read only.
- Check whether "DND hints" are on (`core show hints` lists `*76305`) and what state a SIP.js subscription to it reports with DND on and off.

Results on 2026-11-29 (read only, run by you on the PBX):

| Check | Found |
| :--- | :--- |
| Versions | Asterisk 22.11.0, FreePBX 17 (`core` 17.0.18.54, `webrtc` 17.0.3.2, `cdr`, `callrecording`). The `donotdisturb` module is in the feature codes |
| DND feature codes | `*78` DND on, `*79` DND off, `*76` DND toggle, all enabled, no custom codes. The spec's `*76` and `*77` were wrong: `*76` would toggle, so **Away** could turn DND off. Defaults changed to `*78` and `*79` |
| DND hints | Not available. `core show hints` lists only `305@ext-local` (`PJSIP/305&PJSIP/99305,CustomPresence:305`), no `*76305`. There is no `ext-dnd-hints` context, and `DYNAMICHINTS` is `0`. So the browser cannot subscribe to DND today (decision 1a) |
| DND state | `database show DND` is empty: nobody has DND on |
| Extension 305 | PJSIP endpoint with `webrtc: yes`, DTLS with the PBX's own certificate, ICE, `rtcp_mux`, AVPF, `dtmf_mode: rfc4733`, `allow_subscribe: yes`, up to 5 contacts. Not registered when checked |
| WebSocket | Asterisk HTTPS on `0.0.0.0:8089` with `/ws`, and a `wss` transport. Port 8089 is listening |
| CDR (for 009) | MariaDB `asteriskcdrdb` with `cdr` and `cel`. `cdr` has `linkedid`, `uniqueid`, `recordingfile`, `cnum`, `dst`, `disposition`, `billsec`. MariaDB listens on `127.0.0.1:3306` only, so the Frappe server cannot reach it without a PBX change |
| Recordings (for 009) | `/var/spool/asterisk/monitor/<year>/…`, WAV. Apache serves 80 and 443 |


### Phase 1: the icon and the panel

- Build: the navbar icon and its dot, the panel with the dial pad and recent calls.
- Check automatically: a backend test that `get_my_recent_calls` returns only the session user's calls.
- Check by hand: open `/app`, the dot turns green after registration. Dial 302 from the panel.

### Phase 2: Away

- Build: the toggle, `set_availability(status)`, the DND feature code call.
- Check automatically: a backend test that `set_availability` changes only the session user's record.
- Check by hand: set **Away**, call 305 from a desk phone, it does not ring the browser or the desk phone. Set **Available**, it rings.

### Phase 3: follow DND set on a desk phone

- Build: the DND hint subscription from decision 1a, or the CDR fallback.
- Check automatically: Vitest that a hint state change sets **Away** and **Available**. With the fallback, a backend test that a `*78` CDR row sets **Away**.
- Check by hand: dial `*78` on the desk phone of extension 305. The browser dot turns amber. Dial `*79`, it turns green.

## Tests

- Unit: `get_my_recent_calls`, `set_availability`.
- Playwright: open the panel, switch to **Away**, the dot turns amber.

## Out of scope

- A full Telephony workspace in the sidebar. The **Call Log** list in Desk is enough for now.

## Open questions

None. Answered on 2026-11-28: **Away** never turns on by itself when the user is idle.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Updated with your answers (Calls tab doctypes, Away follows DND both ways, recordings as private files, playable by users on the call and FreePBX Manager).
- 2026-11-28: Confirmed the user turns DND on and off from Frappe, and DND set on a desk phone also shows.
- 2026-11-28: Away stays on when the browser closes; a new login makes the user Available again.
- 2026-11-28: Open question answered: **Away** never turns on by itself when the user is idle.
- 2026-11-28: Away also resets to Available on the first softphone connection each day.
- 2026-11-29: Phase 0 not run: this server cannot reach the PBX shell. The commands are under Phase 0.
- 2026-11-29: Phase 1 done. `PhonePanel.vue` mounted in the navbar before the notifications bell, with Espresso's `es-line-call` icon and the dot from `softphone/availability.js`. The panel has the extension and availability, a number box, a dial pad and **Call** (through `phone.call`, so the dialing rules apply), and **Recent calls** from `freepbx.api.call_log.get_my_recent_calls` (`freepbx/services/recent_calls.py`). `get_sip_config` returns `availability`, kept in the phone state when a call closes. 4 backend tests (own calls only, newest first; the other number and the linked name; **No outcome** on answered calls only; the limit kept between 1 and 20) and 4 Vitest tests for the dot. Checked in the browser as a test user with extension 9399, with the PBX WebSocket blocked so nothing reached the PBX: the dot was grey before registering, green with `registered` set, amber with **Away**; typing `30`, pressing **2** on the pad and **Call** dialed `302` and closed the panel; **Enter** dials too; the call-back icon dialed the row's number; a row opened its **Call Log**; **Escape** and a click outside close the panel; at 390 px the panel spans the screen. New guide `docs/guides/phone-panel.md`. Differs from plan: decisions 6 to 8. Not done by hand: the green dot after a real registration, and dialing 302 from the panel (needs the PBX).
- 2026-11-29: Phase 2 done. **DND On Code** and **DND Off Code** on **FreePBX Settings** (an **Availability** section, digits, `*` and `#` only) with the patch `set_dnd_codes` storing `*76` and `*77`; **Availability Reset On** on the agent. `freepbx/services/availability.py`: `set_availability`, `take_daily_reset` and the `on_login` hook. `freepbx.api.softphone.set_availability`; `get_sip_config` also returns `dnd_on_code`, `dnd_off_code` and `reset_availability`. In the softphone, `setAvailability` dials the code (decision 9) and saves only after the PBX took it; on the first registration with `reset_availability` it dials the off code. The panel has **Available** and **Away** with **Telling the PBX...** while it works. 8 backend tests (only the session user's record changes, a bad status and a user without an agent refused, the codes and status in `get_sip_config`, the reset once a day, login clears only that user's reset, a code with other characters refused), 5 Vitest tests (`*76` for Away saved only after the PBX hung up, `*77` for Available, a refused code keeps the status with **Could not set Away: the PBX answered 404**, refused during a call and when not connected, the same status dials only when forced), and `tests/e2e/phone-panel.spec.js` (needs the PBX). Checked on evergro.local: a real login cleared **Availability Reset On**, and the next `/app` load got `reset_availability: true` with the codes `*76` and `*77`; the switch was off while not connected; with the PBX call stubbed in the browser, **Away** showed **Telling the PBX...**, kept the dot green until the code call ended, then turned it amber, showed **Ext 9399 · Away**, and saved **Away** on the agent through the real API. Differs from plan: decisions 9 to 11. Not done by hand (needs the PBX): set **Away**, call 305 from a desk phone, neither the browser nor the desk phone rings; set **Available**, it rings. Or run `yarn e2e` with `FREEPBX_E2E_WSS` set for `phone-panel.spec.js`.
- 2026-11-29: Phase 0 run by you on the PBX, read only (results under Phase 0). Our FreePBX uses `*78` for DND on and `*79` for DND off; `*76` is the toggle, so the phase 2 defaults (`*76`, `*77`) would have toggled DND instead of setting it. Fixed: defaults `*78` and `*79` in **FreePBX Settings** and `DEFAULT_CODES`, and the patch `set_dnd_codes` now also replaces the old `*76` and `*77` (only those exact values), re-run once through its line in `patches.txt`. evergro.local now has `*78` and `*79`. A backend test for the patch fails on the old patch and passes on the fix. DND hints are off (no `*76305` hint, no `ext-dnd-hints`), so phase 3 cannot subscribe to them without a PBX change.
- 2026-11-29: On the real PBX, **Away** failed with **Could not set Away: the PBX did not answer**, the message for a code call that never got an answer. The `donotdisturb` module was not in your `fwconsole ma list`, and the PBX has no DND hints, so `*78` probably reaches no DND dialplan. Not fixed yet, waiting on the read-only checks. The phone now says which way a code call failed (no answer in 15 s, a SIP code, or ended without answering) and logs each response in the browser console. 1 more Vitest test.
- 2026-11-29: Cause found, read only on the PBX: the FreePBX `donotdisturb` module is not installed. `fwconsole ma list` does not list it, `app-dnd-on` and `app-dnd-off` do not exist, and `*78@from-internal` does not exist; Asterisk logged `305: Call (WSS:…) to extension '*78' rejected because extension not found in context 'from-internal'`. The `*76`, `*78`, `*79` rows in `featurecodes` are left over without the module. The browser side worked: 305 registered over WSS and dialed `*78`. Fix is on the PBX (install and enable `donotdisturb`, then `fwconsole reload`), waiting for your approval. DND hints come from the same module, so phase 3 is checked again after it is on.
- 2026-11-29: You installed and enabled `donotdisturb` 17.0.2.3 on the PBX and ran `fwconsole reload`. `*78@from-internal` now answers, waits 1 s, sets `DB(DND/<ext>)`, sets the device state, plays the message and hangs up. **Away** now works from the panel (checked by you). Each extension hint now includes `Custom:DND<ext>`, and `_*76X.@ext-dnd-hints` => `Custom:DEVDND${EXTEN:3}` exists, so decision 1a's hint is available.
- 2026-11-29: Phase 3 done. `softphone/dnd_watch.js` (decisions 12 and 13), started on each registration and stopped with the phone. **DND Toggle Code** (`*76`) on **FreePBX Settings**, stored by the same patch (re-run once). 5 Vitest tests (the `*76305` dialog subscription and its `Accept` header, Asterisk's dialog-info read as **Away** and **Available**, a change on the PBX sets and saves **Away** then **Available**, nothing saved when unchanged or while the panel is changing it, one subscription at a time and a new one after it ended), and the backend test for the codes in `get_sip_config`. Not done by hand (needs the PBX): with 305 open in the browser, turn DND on for 305 outside Frappe; the dot turns amber within seconds; turn it off, it turns green.
- 2026-11-29: Hand checks done by you on the PBX: with **Away**, a call to 305 did not ring; with **Available**, it rang; turning DND on and off for 305 outside Frappe moved the dot to amber and back to green. Spec done.
