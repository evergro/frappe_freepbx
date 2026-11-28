# Call controls and wrap-up

Date: 2026-11-28
Status: **Draft.**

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
| 7 | Wrap-up method | `freepbx.api.call_log.save_wrap_up(call_id, outcome, notes)` checks the user was on the call, then writes `summary` and `type_of_call` itself. ERPNext's `add_call_summary_and_call_type` is not reused because it saves the summary as a Comment, not in `summary` |
| 8 | Skipping wrap-up | Closing the card without saving keeps the call, with no outcome. The phone panel (006) shows it as **No outcome** so it can be filled later |

## Data

Writes `summary` and `type_of_call` on **Call Log**, creates **ToDo** or **CRM Task**. Adds four **Telephony Call Type** records in `after_migrate`.

## Phases

### Phase 0: check the PBX

- Check extension 305's DTMF mode (`rfc4733` or `info`) and that music on hold is set, read only.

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
