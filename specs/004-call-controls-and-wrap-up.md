# Call controls and wrap-up

Date: 2026-11-28
Status: **Done** (2026-11-28).

## Problem

After spec 002 a user can talk and hang up, nothing more. They cannot mute, hold the caller, press menu digits, write notes or record what came of the call, so the call history says that a call happened but not why.

## Goal

- On a call the card has **Mute**, **Hold**, **Keypad** and **Transfer** (spec 005), a **Notes for this call** box, **Add task** and **Hang up**, as in the mockup.
- **Hold** turns the card header amber and the caller hears hold music from the PBX.
- After the call the card shows **Call ended · 4 min 12 s**, an outcome list, a notes box and **Save and close**.
- The notes and outcome are saved on the **Call Log**.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Mute | Disable the local audio track in SIP.js. No PBX change |
| 2 | Hold | SIP re-INVITE with `sendonly` (SIP.js `hold`). The PBX plays music on hold. The **Call Log** status stays **In Progress** |
| 3 | Keypad | RFC 2833 DTMF through SIP.js `sessionDescriptionHandler.sendDtmf`. Phase 0 checks the extension's DTMF mode |
| 4 | Notes | Typed notes are saved every few seconds while on the call, to `summary` on **Call Log**, so a closed tab does not lose them |
| 5 | Outcome | `type_of_call` on **Call Log**, a link to the standard **Telephony Call Type**. `after_migrate` adds **Quote requested**, **Schedule confirmed**, **Needs a call back**, **No action** when ERPNext is installed. Staff can add more in Desk |
| 6 | Add task | Follows the screen the user is on (decided 2026-11-28). In Desk: a **ToDo** assigned to the user, referencing the matched person (or the **Call Log** when nobody matched). On `/crm`: a **CRM Task** assigned to the user, linked to the matched CRM Lead or CRM Deal when there is one. On a CRM-only site it is always a **CRM Task**. One method, `freepbx.api.call_log.add_task(call_id, title, due_date)`, picks the doctype |
| 6a | Due date picker | Desk's own **Date** control (`frappe.ui.form.make_control`), mounted when the task form opens, so the calendar and the date format are the same as every Date field in Desk. It opens above the field, because the card sits at the bottom of the screen. Not frappe-ui's `DatePicker`: frappe-ui needs Tailwind, which Desk bundles do not have (spec 002), decided 2026-11-29 |
| 7 | Wrap-up method | `freepbx.api.call_log.save_wrap_up(call_id, outcome, notes)` checks the user was on the call, then writes `summary` and `type_of_call` itself. ERPNext's `add_call_summary_and_call_type` is not reused because it saves the summary as a Comment, not in `summary` |
| 8 | Skipping wrap-up | Closing the card without saving keeps the call, with no outcome. The phone panel (006) shows it as **No outcome** so it can be filled later |
| 9 | Outcome list in the card | `get_sip_config` returns `call_types`, read on the server. **Telephony Call Type** is readable only by System Manager, so this avoids a new permission row and a second request. A type added in Desk shows after the next page load |
| 10 | Which calls get the after-call screen | Only answered calls. A missed, declined, cancelled or busy call shows its result for 3 seconds and closes, as in spec 002 |
| 11 | Notes while typing | Saved 2 seconds after the user stops typing, through `save_wrap_up` with an empty outcome, which keeps any outcome already saved. Closing the card or a new call saves unsaved notes first |
| 12 | Notes without ERPNext | On a **CRM Call Log** the notes go in an **FCRM Note** linked from `note`, the way CRM stores call notes. There is no outcome list, because **Telephony Call Type** is an ERPNext doctype |
| 13 | Card above dialogs | The card's z-index is 2010, above Frappe's dialogs (2000). Before, an open dialog covered the card, so staff could not press **Accept** or **Save and close**. Frappe's alerts (`#alert-container`, 1050) are lifted to 2020, so the phone's own messages still show above it |
| 14 | Which task doctype, until spec 008 | The doctype follows the call record: a **Call Log** gets a **ToDo**, a **CRM Call Log** gets a **CRM Task**. Today the phone runs only in Desk, so this matches decision 6. When spec 008 puts the phone on `/crm`, `add_task` needs to know the screen and gains an argument for it |
| 15 | Who the ToDo references | The first Customer, Supplier or Lead in the call's `links`, else the Contact, else the **Call Log**. The toast names that record, or says **Task added** when it is the call |
| 16 | Add task after the call | **Add task** also shows on the after-call screen, so a task thought of after hanging up is not lost |
| 18 | Card changes after your first check (2026-11-28) | **Add task** is a round clipboard button in the row with mute, hold and keypad (and the only button there after the call). The notes box has a **Notes** label. Each keypad press plays its DTMF tone pair locally (`playKeyTone` in `tones.js`, called by `sendDigit`, so a click and a key sound the same). While the keypad is open, the computer's `0` to `9`, `*` and `#` press it, except while typing in a field |
| 17 | CRM Task permission | CRM assigns a new **CRM Task** as the session user, so `add_task` checks create permission on **CRM Task** first and fails with `PermissionError` instead of half way through |

## Data

Writes `summary` and `type_of_call` on **Call Log**, creates **ToDo** or **CRM Task**. Adds four **Telephony Call Type** records in `after_migrate`.

## Phases

### Phase 0: check the PBX

- Check extension 305's DTMF mode (`rfc4733` or `info`) and that music on hold is set, read only.

Results on 2026-11-28: not run. This server has no access to the PBX, so you run these on the PBX (read only):

| Check | Command | Expected |
| :--- | :--- | :--- |
| DTMF mode | `asterisk -rx 'pjsip show endpoint 305' \| grep -E 'dtmf_mode\|moh_suggest'` | `dtmf_mode : rfc4733` (FreePBX's default). `info` means decision 3 must send SIP INFO instead |
| Music on hold | `asterisk -rx 'moh show classes'` | A `default` class with files |

### Phase 1: notes and the after-call screen

- Build: the notes box, the `wrap` state, the outcome list, `save_wrap_up`, the call types.
- Check automatically: a backend test that `save_wrap_up` sets both fields and refuses a user who was not on the call.
- Check by hand: call 302, type a note, hang up, pick **Schedule confirmed**, **Save and close**. The **Call Log** and the Customer's **Calls** tab show the outcome.

### Phase 2: mute, hold and keypad

- Build: the three buttons, the amber header while on hold.
- Check automatically: Vitest on the state flags (hold and mute toggle, both clear on hang up).
- Check by hand: on a call to 302, mute (302 hears nothing), hold (302 hears music), keypad (call a PBX IVR and press 1).

### Phase 3: add task

- Build: **Add task** with a toast **Task added to Thabo Nkosi**.
- Check automatically: a backend test that the **ToDo** references the matched Customer and is assigned to the user.
- Check by hand: the task appears in the user's **ToDo** list.

## Tests

- Unit: `save_wrap_up` permissions, ToDo reference.
- Playwright: notes and outcome saved after a call.

## Out of scope

- Transfer (spec 005). Recording (spec 009).

## Open questions

None. Answered on 2026-11-28: The outcome is not required. A call without one shows as **No outcome** in the phone panel.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Review fixes: checked Call Log, CRM Call Log and ERPNext facts on evergro.local and corrected the spec to match (see data-model.md).
- 2026-11-28: **Add task** makes a CRM Task on `/crm` and a ToDo in Desk.
- 2026-11-28: Open question answered: The outcome is not required. A call without one shows as **No outcome** in the phone panel.
- 2026-11-28: Phase 0 not run: this server cannot reach the PBX shell. The commands are in Phase 0. Phase 2 builds on the defaults (RFC 4733 and the `default` music class) and is checked when you run them.
- 2026-11-28: Phase 1 done. `save_wrap_up` (service and API), the four **Telephony Call Type** records in `after_migrate`, `call_types` in `get_sip_config`. The card: a notes box while connected, saved as the user types, and the `wrap` phase with **Call ended · 4 min 12 s**, the outcome list, the notes and **Save and close**. 6 backend tests (both fields saved, notes keep the outcome, a user not on the call is refused, an unknown outcome is refused, the outcome list, the FCRM Note on a CRM Call Log), 5 Vitest tests on the wrap-up, and `tests/e2e/wrap-up.spec.js` (needs `FREEPBX_E2E_WSS`). Checked in the browser with a test user and the PBX blocked: notes typed during the call reached `summary`, then picking **Schedule confirmed** and **Save and close** wrote `type_of_call` and closed the card; the outcome shows on the **Calls** tab row. New guide `docs/guides/after-a-call.md`. Differs from plan: decisions 9 to 13 added. Not done by hand: a real call to 302 (needs the PBX).
- 2026-11-28: Phase 2 done. `toggleHold` sends a re-INVITE with `hold` in `sessionDescriptionHandlerOptionsReInvite` (the way SIP.js's SessionManager does), and sets **On hold** only when the PBX accepts. `applyHoldAndMute` turns the sent and played tracks off while on hold, and keeps the microphone off when a muted user resumes. `sendDigit` sends RFC 4733 through `sendDtmf`. The card has hold and keypad buttons, the keypad grid, and an amber top with **On hold**. 6 Vitest tests (hold and resume, a refused hold, mute kept through hold, a digit, a wrong key, both flags cleared on hang up). Checked in the browser with a fake SIP session: clicking **Hold** sent the re-INVITE with hold on and stopped both tracks, the keypad sent `1`, **Resume** turned both back on and brought the timer back. New guide `docs/guides/during-a-call.md`; the old on-call screenshot (only mute and hang up) is replaced. Differs from plan: hold is built without SIP.js's SessionManager, because the phone uses the plain `UserAgent`. Not done by hand: 302 hears nothing when muted, music when held, and an IVR takes `1` (needs the PBX and Phase 0).
- 2026-11-28: Phase 3 done. `freepbx/services/tasks.py` and `freepbx.api.call_log.add_task`: a **ToDo** for the user referencing the matched person (decision 15), or a **CRM Task** next to a **CRM Call Log**. The card has **Add task** under the notes, with a title, an optional due date and the toast **Task added to …**. 6 backend tests (the ToDo references the matched Customer and is allocated to the user, an unmatched call gets the **Call Log**, the title is escaped, a user not on the call and an empty title are refused, the **CRM Task** and its permission) and 2 Vitest tests. Checked in the browser with the test user: a call to the demo supplier's number, **Add task** with **Send the quote for the back lawn** and 1 December, showed **Task added to Lawn Pro Equipment (test)** and the ToDo at the top of the user's **ToDo** list, referencing the Supplier. Differs from plan: decisions 14 to 17; the toast was hidden behind the card after decision 13, fixed by lifting Frappe's alerts.
- 2026-11-28: Changes from your check (decision 18): round **Add task** button, **Notes** label, key tones, and keyboard digits on the keypad. Vitest checks the tone plays only for a sent key. Checked in the browser: a click on 5 and the keyboard's 1 and # each sent the digit and started a two-tone sound, a 7 typed in **Notes** went into the notes and not to the keypad. Screenshots retaken.
- Still to check by hand, with the PBX: (1) Phase 0's two read-only commands; (2) call 302, type a note, hang up, pick **Schedule confirmed**, **Save and close**, and see the outcome on the **Call Log** and the **Calls** tab; (3) on a call to 302, mute (302 hears nothing), hold (302 hears music), and the keypad on a PBX menu; (4) **Add task** on that call shows in your **ToDo** list. Or run `yarn e2e` with the variables in `tests/e2e/README.md` for the wrap-up test.
- 2026-11-29: Reported: hold did not work on a real call. The browser log showed two causes. (1) The browser's WebSocket to the PBX closed and could not reconnect for at least 30 seconds, so the hold re-INVITE got no answer (408). The PBX answered from the Frappe server at the same time, so the link between that browser and the PBX dropped; the PBX logs for that minute are still to check. (2) Our bug: SIP.js's browser handler has no `rollbackDescription`, so after the failed re-INVITE the peer connection stayed in `have-local-offer` and every later hold or resume failed with **Invalid signaling state**. Fixed: `toggleHold` rolls the offer back (`setLocalDescription({type: "rollback"})`) after a failed re-INVITE, and does not send one while the user agent is not connected, saying so instead. 2 Vitest tests, failing before the fix and passing after.
- 2026-11-28: Checked by the user on a real call: notes and outcome, mute, hold, keypad with tones and keyboard digits, and **Add task** all work. The keypad working on the PBX menu confirms Phase 0's DTMF mode. Done.
- 2026-11-29: Checked by the user on a real call after the fix: hold works.
- 2026-11-29: The task due date uses Desk's own date picker instead of the browser's (decision 6a), asked for by the user. Its input is made by Desk outside the card, so the card's field style reaches it through `:deep`. New Playwright test in `wrap-up.spec.js` (no PBX: it mocks `get_sip_config` with a closed local port): it opens the task form after a call, picks a day in Desk's calendar and checks the field shows it in the user's date format; it fails on the old `type="date"` input. Checked in the browser at 1280 px and 390 px: the calendar opens above the field and the form keeps `YYYY-MM-DD`. New screenshots `softphone-add-task-light.webp` and `-dark.webp`.
