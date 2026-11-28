# Transfer

Date: 2026-11-28
Status: **In progress.**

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
