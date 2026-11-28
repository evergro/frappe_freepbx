# FreePBX CDR sync and recordings

Date: 2026-11-28
Status: **Draft.** Needs PBX access agreed first (open question 1 in `README.md`).

## Problem

Calls made or taken on a desk phone or a softphone outside Frappe leave no trace in Frappe, and a browser call has no recording. The call history in Frappe does not match what FreePBX knows.

## Goal

- Every call in FreePBX's CDR is in Frappe within 5 minutes, as a **Call Log** linked to the staff user who owns the extension and to the person on the other end.
- A call made in the browser is not stored twice: the CDR fills in its recording link and final duration.
- A call on an extension that no Frappe user owns is logged to the fallback user in **FreePBX Settings**.
- The recording plays inside Frappe, in the Desk **Calls** tab and in CRM's call activity, for the users on the call and **FreePBX Manager** only.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | How we read the CDR | Read-only MySQL user on `asteriskcdrdb`, reachable only from the Frappe server's IP, read with `pymysql` (already installed). Decided 2026-11-28. The firewall rule and the MySQL grant are made only after you approve the exact change |
| 2 | Schedule | `scheduler_events` cron `*/5 * * * *`. Reads rows with `calldate >= last_cdr_sync - 10 minutes`, then sets `last_cdr_sync`. The overlap catches late rows, and the `id` makes a second read harmless |
| 3 | One call | Rows are grouped by `linkedid`, so a call through a ring group or a transfer is one call per staff leg |
| 4 | Direction and user | An extension in `src` is outgoing from that extension, in `dst` or `dstchannel` incoming to it. The extension's **FreePBX Telephony Agent** user is `employee_user_id`. No match: `fallback_user` |
| 5 | Matching a browser call | By `linkedid` if the browser knows it (Phase 0), else by same extension, same match key, start within 60 seconds. A match is updated, never duplicated. No match: a new **Call Log** with `id = "cdr-" + linkedid` |
| 6 | Status | `disposition`: `ANSWERED` → **Completed**, `NO ANSWER` → **No Answer**, `BUSY` → **Busy**, `FAILED` → **Failed**. `billsec` is the duration |
| 7 | Unknown numbers | A call whose number matches nobody goes to spec 010 |
| 8 | Recordings: where | Read from FreePBX every time they are played, never stored in Frappe (decided 2026-11-28). `freepbx.api.recording.get_recording(call_id)` checks who may listen, then streams the file from the PBX and passes the browser's `Range` header through, so the player shows the length and can seek. The PBX address and login never reach the browser |
| 8a | Recordings: `recording_url` | **Call Log** stores `/api/method/freepbx.api.recording.get_recording?call_id=<id>`, which ERPNext's **Call Log** form already puts in an `<audio>` tag. The PBX file path from the CDR goes in the same URL: `…get_recording?call_id=<id>&file=YYYY/MM/DD/<recordingfile>` (decided 2026-11-28, no custom field). `get_recording` reads `file` from the **saved** record's `recording_url`, never from the request, and refuses any path that is not `YYYY/MM/DD/<name>.<wav|mp3|gsm>`, so a browser cannot ask for another file |
| 8b | Recordings in CRM | **CRM Call Log** stores the same URL. CRM turns any URL that is not a site file into its own proxy link `crm.integrations.api.get_recording_url?call_log_name=…`. This app overrides that method with `override_whitelisted_methods` (as it does today for `is_call_integration_enabled`): a **FreePBX** call is streamed by `get_recording`, any other medium goes to CRM's own function. CRM's **Listen** button and `AudioPlayer` then play it, with no CRM change |
| 8c | Recordings: who can play | Only the users on the call and **FreePBX Manager** (decided 2026-11-28). Checked in `get_recording` |
| 8d | Recordings: how fetched | An HTTPS folder on the PBX's own Apache pointed at `/var/spool/asterisk/monitor`, behind a password and allowed only from the Frappe server's IP (decided 2026-11-28). Apache answers byte ranges itself. Frappe fetches with `requests` (already installed), the same pinned, no-redirect way CRM's proxy does. Format kept as the PBX writes it (WAV by default). The Apache change is made only after you approve it |
| 8e | Calls with no real number | A withheld caller (`Anonymous`, empty) is logged but never classified (spec 010). A call to a feature code (a number starting with `*`, such as the DND codes) is not logged as a call. The sync still reads DND codes for spec 006 |
| 9 | Errors | A failed sync logs one **Error Log** with the CDR row id and stops, so `last_cdr_sync` does not move past an unsynced row |

## Data

Adds the CDR and recording settings to **FreePBX Settings** (`data-model.md`). Writes **Call Log** (and the mirror through spec 007).

## Phases

### Phase 0: check the PBX

- Ask before any PBX or firewall change. Agree the access method from decision 1.
- Read 20 recent CDR rows and record which columns hold the extension, the outside number, `linkedid` and `recordingfile`.
- Check whether calls are recorded today, where files are kept, their format and size per minute.
- Today's phone does not read the `linkedid` (checked 2026-11-28 in the fork's `FreePBXCallUI.vue`). Check whether FreePBX can add it as a SIP header with a dialplan change. Ask before making that change. Until then, decision 5 matches on time.
- Confirm CRM's `get_recording_url` can be overridden through `override_whitelisted_methods` while CRM's `as_dict` keeps building the link to it.
- Draft the exact Apache folder config, the MySQL grant and the firewall rule, and get your approval before applying any of them.

### Phase 1: sync outside calls

- Build: settings fields, the scheduled job, decisions 2 to 6 and 9.
- Check automatically: backend tests with fake CDR rows: an outgoing desk phone call, an incoming ring group call answered by 302, a missed call, the same rows read twice (one **Call Log** each).
- Check by hand: call a test customer from a desk phone on extension 302, wait 5 minutes, and see the call on the Customer's **Calls** tab for 302's user.

### Phase 2: merge browser calls

- Build: decision 5.
- Check automatically: a test with a browser **Call Log** and a CDR row 20 seconds later: one record, duration from `billsec`.
- Check by hand: call from Desk, wait for the sync, and still see one row.

### Phase 3: recordings

- Build: decisions 8 to 8d: `get_recording` with `Range` passthrough, the CRM `get_recording_url` override, `recording_url` on both logs, **Listen** in the **Calls** tab.
- Check automatically: tests that `recording_url` is the same on **Call Log** and **CRM Call Log**, that a user who was not on the call gets `PermissionError` from both `get_recording` and CRM's `get_recording_url`, that a **FreePBX Manager** gets the audio, that a `Range: bytes=0-99` request answers 206 with 100 bytes, and that a Twilio call still goes to CRM's own function.
- Check by hand: play the same recorded call in the Desk **Calls** tab, on the **Call Log** form and in CRM's call activity, and seek to the middle.

## Tests

- Unit: grouping, direction, status map, matching window, run twice, permissions on recordings.
- Playwright: play a recording in the **Calls** tab (skipped without a PBX).

## Out of scope

- Live call events from the PBX (AMI). The 5 minute delay is accepted.
- Changing what FreePBX records.

## Open questions

None.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Updated with your answers (Calls tab doctypes, Away follows DND both ways, recordings as private files, playable by users on the call and FreePBX Manager).
- 2026-11-28: Recordings are streamed from FreePBX on every play, not copied into Frappe. CRM plays them through an override of its `get_recording_url`.
- 2026-11-28: Recordings fetched over HTTPS from the PBX's Apache, file path kept in `recording_url`, CDR read through a read-only MySQL user, withheld and feature-code calls handled.
