# Transfer

Date: 2026-11-28
Status: **Done** (2026-11-29). A blind transfer of a real outside call was checked against the PBX on 2026-11-30. The attended transfer by hand is still open (listed in Progress).

## Problem

When a caller needs someone else, staff tell them to phone back on another number. The browser cannot pass the call on.

## Goal

- **Transfer** on a call opens a list of targets: ring groups (for example **Sales queue**) and colleagues with their extension and whether they are free.
- **Blind** sends the caller straight over and the user drops off.
- **Attended** puts the caller on hold and calls the colleague first. The user then picks **Complete transfer** or **Back to caller**.
- The call history shows who handled the call and who it went to.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Blind | SIP REFER to the target (SIP.js `session.refer(target)`) |
| 2 | Attended | Hold the caller, start a second session to the colleague, then REFER the caller with `Replaces` to the second session (SIP.js `session.refer(otherSession)`) |
| 3 | Targets | `freepbx.api.softphone.get_transfer_targets()` returns enabled **FreePBX Telephony Agent** users (name, extension, availability) and the ring groups listed in a **FreePBX Settings** table `transfer_targets` (label, number). Ring groups are not read from the PBX |
| 4 | Free or busy | **Away** from spec 006, and **On a call** when that user has a **Call Log** in **In Progress**. Nothing is read from the PBX |
| 6 | Where the call went | On a successful transfer the phone adds **Transferred to <target>.** to the call's notes (`summary`), which the user can still edit. This meets the goal "the call history shows who it went to" without a custom field |
| 7 | When the transfer is done | Our leg ends when the PBX's NOTIFY reports `200`. Asterisk normally hangs up our leg itself; the phone sends BYE too in case it does not. A NOTIFY with `3xx` to `6xx` keeps the caller with the user and says so |
| 8 | Reading the targets | `get_transfer_targets` is `GET`, so the bundle uses `frappe.call` with `type: "GET"` (`frappe.xcall` always posts) |
| 9 | Back to caller | Ends the colleague's call and returns to the call with the caller still on hold, as Phase 2's check says. The amber top shows it, and the user clicks play to talk again |
| 10 | While speaking to the colleague | The round buttons are replaced by **Back to caller** and **Complete transfer**, so mute, hold and the keypad cannot act on the wrong call. **Complete transfer** is off until the colleague answers, because SIP.js can only REFER with `Replaces` to an established call. No **Call Log** is written for the call to the colleague: it is an internal call, and the colleague's own leg is logged by their browser or the CDR sync (decision 5) |
| 12 | One panel at a time (decided 2026-11-29) | The keypad, the transfer list and the task form share the space under the buttons, so opening one closes the others. One `panel` value in the card holds which is open. The task form stays open on the after-call screen; the keypad and transfer close when the call ends |
| 11 | Code layout | Blind and attended transfer live in `public/js/softphone/transfer.js` (class `Transfer`, `phone.transfers`), so `phone.js` stays under 500 lines |
| 5 | Call record | The first **Call Log** ends with status **Completed** for the transferring user. The colleague's leg is a new **Call Log** (from the CDR sync, spec 009, or their own browser if they answered there). Both link to the same person |

## Data

Adds a child table **FreePBX Transfer Target** (`label`, `number`) on **FreePBX Settings**. Reason: ring group numbers are config, and the global rules say no hard-coded numbers. Listed in `data-model.md`.

## Phases

### Phase 0: check the PBX

- Confirm FreePBX accepts REFER from WebRTC extensions (`allow_transfer` on the PJSIP endpoint) and list the ring groups and their numbers, read only.

Results on 2026-11-28: not run. This server has no access to the PBX, so you run these on the PBX (read only):

| Check | Command | Expected |
| :--- | :--- | :--- |
| REFER allowed | `asterisk -rx 'pjsip show endpoint 305' \| grep allow_transfer` | `allow_transfer : true` (FreePBX's default) |
| Ring groups | **Applications** > **Ring Groups** in the FreePBX admin, or `asterisk -rx 'dialplan show ext-group'` | The numbers to type into **FreePBX Settings** > **Transfer Targets** |

### Phase 1: blind transfer

- Build: the transfer view with the **Blind** and **Attended** toggle, the target list, blind REFER.
- Check automatically: a backend test of `get_transfer_targets` (only enabled users, no passwords in the response).
- Check by hand: call 305 from a desk phone, answer in the browser, blind transfer to 302. 302 rings and talks to the caller, and the browser card goes to the after-call screen.

### Phase 2: attended transfer

- Build: the second session, **Speaking to Maria. Thabo is on hold.**, **Complete transfer** and **Back to caller**.
- Check automatically: Vitest on the transfer states (cancel returns to `active` with the caller still held).
- Check by hand: the same call, attended to 302, speak to 302, complete. Then repeat and choose **Back to caller**.

## Tests

- Unit: target list, transfer state machine.
- Playwright: blind transfer between two SIP.js test clients.

## Out of scope

- Conference calls. Parking. Reading queue state from the PBX.

## Open questions

None. Answered on 2026-11-28: Ring groups are typed into **FreePBX Settings**, not read from FreePBX.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Open question answered: Ring groups are typed into **FreePBX Settings**, not read from FreePBX.
- 2026-11-28: Phase 0 not run: this server cannot reach the PBX shell. The commands are in Phase 0.
- 2026-11-28: Phase 1 done. **FreePBX Transfer Target** (child table) and **Transfer Targets** on **FreePBX Settings**, numbers checked to digits, `*` and `#`. `freepbx/services/transfer.py` and `freepbx.api.softphone.get_transfer_targets`. Blind transfer in the core (`transfer`, `onTransferNotify`), a transfer button and panel on the card with **Blind** and a disabled **Attended** until phase 2. The card is 280 px wide to fit six round buttons. 4 backend tests (ring groups and other enabled agents only, no password, Away and On a call, a user without an extension refused, a bad number refused), 4 Vitest tests, and `tests/e2e/transfer.spec.js` (needs the PBX and `FREEPBX_E2E_TRANSFER_TARGET`). Checked in the browser with a fake SIP session: the list showed a test ring group and a colleague with **Ext 305 · Available**; picking the ring group sent REFER to `sip:600@…`, showed **Transferring to Sales queue (test)...**, and on a `200` NOTIFY sent BYE and opened the after-call screen; the **Call Log** ended **Completed** with **Transferred to Sales queue (test).** in its notes. New guide `docs/guides/transfer-a-call.md`. Differs from plan: decisions 6 to 8. Not done by hand: a real blind transfer to 302 (needs the PBX).
- 2026-11-28: Phase 2 done. `consult` holds the caller and calls the colleague on a second `Inviter`, `complete` sends REFER with the colleague's session (`Replaces`), `back` ends the colleague's call, and a caller hanging up ends it too. The card's **Attended** option, **Calling …** and **Speaking to … . … is on hold.**, **Back to caller** and **Complete transfer**. Blind transfer moved into the same `Transfer` class. 5 more Vitest tests (hold and call the colleague, back to caller keeps the caller held, complete refers with the colleague's session, no answer, the caller hanging up). Checked in the browser with fake SIP sessions: **Complete transfer** was off while calling and on once answered; **Back to caller** ended the colleague's call with the caller still on hold; **Complete transfer** showed **Transferring to Sipho Dlamini (test)...** and on a `200` NOTIFY ended both calls and opened the after-call screen with the transfer in the notes. Differs from plan: decisions 9 to 11.
- 2026-11-29: One panel at a time (decision 12). Checked in the browser: transfer, then task, then keypad each closed the one before.
- Still to check by hand, with the PBX: (1) Phase 0's command and your ring group numbers in **FreePBX Settings** > **Transfer Targets**; (2) call 305 from a desk phone, answer in the browser, blind transfer to 302: 302 rings and talks to the caller, and the card shows the after-call screen; (3) the same call, attended to 302, speak to 302, **Complete transfer**; then again with **Back to caller**. Or run `yarn e2e` with `FREEPBX_E2E_TRANSFER_TARGET` for the blind one.
- 2026-11-29: Merged at the user's request before a real transfer was tested: there was no second phone to test with. The hand checks above are still open.
- 2026-11-30: Blind transfer checked against the PBX by `tests/e2e/transfer.spec.js` (spec 011's e2e run): an outside call to the owner's line, answered, then blind-transferred from the browser on 302 to 303, which answered. It passed twice (18:33 and 18:35 UTC, PBX CDR shows the 303 leg each time), and the Call Log notes say **Transferred to Test desk (test).** Still open by hand: Phase 0's ring group numbers in **Transfer Targets**, and the attended transfer with **Complete transfer** and **Back to caller**.
