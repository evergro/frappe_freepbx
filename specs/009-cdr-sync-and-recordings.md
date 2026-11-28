# FreePBX CDR sync and recordings

Date: 2026-11-28
Status: **Draft.** Needs PBX access agreed first (open question 1 in `README.md`).

## Problem

Calls made or taken on a desk phone or a softphone outside Frappe leave no trace in Frappe, and a browser call has no recording. The call history in Frappe does not match what FreePBX knows.

## Goal

- Every call in FreePBX's CDR is in Frappe within 5 minutes, as a **Call Log** linked to the staff user who owns the extension and to the person on the other end.
- A call made in the browser is not stored twice: the CDR fills in its recording and final duration.
- A call on an extension that no Frappe user owns is logged to the fallback user in **FreePBX Settings**.
- The **Calls** tab plays the recording for users allowed to hear it.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | How we read the CDR | Read-only MySQL user on `asteriskcdrdb`, reachable only from the Frappe server's IP. Asking first, because it changes the PBX firewall. Phase 0 can switch this to the FreePBX API if that is preferred |
| 2 | Schedule | `scheduler_events` cron `*/5 * * * *`. Reads rows with `calldate >= last_cdr_sync - 10 minutes`, then sets `last_cdr_sync`. The overlap catches late rows, and the `id` makes a second read harmless |
| 3 | One call | Rows are grouped by `linkedid`, so a call through a ring group or a transfer is one call per staff leg |
| 4 | Direction and user | An extension in `src` is outgoing from that extension, in `dst` or `dstchannel` incoming to it. The extension's **FreePBX Telephony** user is `employee_user_id`. No match: `fallback_user` |
| 5 | Matching a browser call | By `linkedid` if the browser knows it (Phase 0), else by same extension, same match key, start within 60 seconds. A match is updated, never duplicated. No match: a new **Call Log** with `id = "cdr-" + linkedid` |
| 6 | Status | `disposition`: `ANSWERED` → **Completed**, `NO ANSWER` → **No Answer**, `BUSY` → **Busy**, `FAILED` → **Failed**. `billsec` is the duration |
| 7 | Unknown numbers | A call whose number matches nobody goes to spec 010 |
| 8 | Recordings | `recording_url` stores the PBX file name only. `freepbx.api.call_log.get_recording(call_id)` checks the user was on the call or is a **FreePBX Manager**, then streams the file. The PBX address is never sent to the browser |
| 9 | Errors | A failed sync logs one **Error Log** with the CDR row id and stops, so `last_cdr_sync` does not move past an unsynced row |

## Data

Adds the CDR and recording settings to **FreePBX Settings** (`data-model.md`). Writes **Call Log** (and the mirror through spec 007).

## Phases

### Phase 0: check the PBX

- Ask before any PBX or firewall change. Agree the access method from decision 1.
- Read 20 recent CDR rows and record which columns hold the extension, the outside number, `linkedid` and `recordingfile`.
- Check whether calls are recorded today, where files are kept, and whether the browser receives the `linkedid` in a SIP header.

### Phase 1: sync outside calls

- Build: settings fields, the scheduled job, decisions 2 to 6 and 9.
- Check automatically: backend tests with fake CDR rows: an outgoing desk phone call, an incoming ring group call answered by 302, a missed call, the same rows read twice (one **Call Log** each).
- Check by hand: call a test customer from a desk phone on extension 302, wait 5 minutes, and see the call on the Customer's **Calls** tab for 302's user.

### Phase 2: merge browser calls

- Build: decision 5.
- Check automatically: a test with a browser **Call Log** and a CDR row 20 seconds later: one record, duration from `billsec`.
- Check by hand: call from Desk, wait for the sync, and still see one row.

### Phase 3: recordings

- Build: `get_recording`, the player in the **Calls** tab row.
- Check automatically: a test that another user gets `PermissionError` and a **FreePBX Manager** gets the file.
- Check by hand: play a recorded call in the **Calls** tab.

## Tests

- Unit: grouping, direction, status map, matching window, run twice, permissions on recordings.
- Playwright: play a recording in the **Calls** tab (skipped without a PBX).

## Out of scope

- Live call events from the PBX (AMI). The 5 minute delay is accepted.
- Changing what FreePBX records.

## Open questions

1. Should recordings be copied into Frappe files, or always streamed from the PBX? Default: streamed, so the PBX's retention rules stay the only ones.
2. Who may play recordings under POPIA? Default: the users on the call and **FreePBX Manager**.

## Progress

- 2026-11-28: Spec written.
