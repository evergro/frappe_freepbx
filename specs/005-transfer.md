# Transfer

Date: 2026-11-28
Status: **Draft.**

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
| 5 | Call record | The first **Call Log** ends with status **Completed** for the transferring user. The colleague's leg is a new **Call Log** (from the CDR sync, spec 009, or their own browser if they answered there). Both link to the same person |

## Data

Adds a child table **FreePBX Transfer Target** (`label`, `number`) on **FreePBX Settings**. Reason: ring group numbers are config, and the global rules say no hard-coded numbers. Listed in `data-model.md`.

## Phases

### Phase 0: check the PBX

- Confirm FreePBX accepts REFER from WebRTC extensions (`allow_transfer` on the PJSIP endpoint) and list the ring groups and their numbers, read only.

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
