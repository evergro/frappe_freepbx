# FreePBX CDR sync and recordings

Date: 2026-11-28
Status: **Draft.** Needs PBX access agreed first (open question 1 in `README.md`).

## Problem

Calls made or taken on a desk phone or a softphone outside Frappe leave no trace in Frappe, and a browser call has no recording. The call history in Frappe does not match what FreePBX knows.

## Goal

- Every call in FreePBX's CDR is in Frappe within 5 minutes, as a **Call Log** linked to the staff user who owns the extension and to the person on the other end.
- A call made in the browser is not stored twice: the CDR fills in its recording and final duration.
- A call on an extension that no Frappe user owns is logged to the fallback user in **FreePBX Settings**.
- The recording plays inside Frappe, in the Desk **Calls** tab and in CRM's call activity, for the users on the call and **FreePBX Manager** only.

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
| 8 | Recordings: where | The sync copies each recording from the PBX into a private Frappe **File** in the folder **Home/FreePBX Recordings**, attached to the **Call Log**. `recording_url` on **Call Log** and on the mirrored **CRM Call Log** is set to that file's `/private/files/…` URL. Reason: CRM plays a `/private/files/` URL straight from the site (`CRMCallLog.as_dict` sets `recording_url_path` to it), and ERPNext's **Call Log** form puts `recording_url` in an `<audio>` tag, so both play it with no change to CRM or ERPNext. A PBX URL would instead go through CRM's `get_recording_url` proxy, which refuses private-network hosts and only knows Twilio and Exotel logins |
| 8a | Recordings: how fetched | SFTP with a read-only PBX user whose home is `/var/spool/asterisk/monitor`, key path in the site config `freepbx_recordings_key`. The file path comes from the CDR `calldate` and `recordingfile` (`YYYY/MM/DD/<recordingfile>`). Open question 2 in `README.md`, asked before any PBX change |
| 8b | Recordings: who can play | Only the users on the call and **FreePBX Manager** (decided 2026-11-28). A `has_permission` hook on **File** refuses files in **Home/FreePBX Recordings** to anyone else. Hooks can only refuse, so **FreePBX Agent** also gets read on **Call Log** (spec 001), which Frappe needs before it allows an attached file |
| 8c | Recordings: player | Desk **Calls** tab: **Listen** opens `<audio controls preload="none">` in the row, like CRM's call activity. CRM: its own **Listen** button and `AudioPlayer`, unchanged. Frappe serves private files with byte ranges, so the player shows the length and can seek |
| 8d | Recordings: format | Kept as the PBX writes them (WAV by default, which every browser plays). Phase 0 checks the format and size per minute |
| 9 | Errors | A failed sync logs one **Error Log** with the CDR row id and stops, so `last_cdr_sync` does not move past an unsynced row |

## Data

Adds the CDR and recording settings to **FreePBX Settings** (`data-model.md`). Writes **Call Log** (and the mirror through spec 007).

## Phases

### Phase 0: check the PBX

- Ask before any PBX or firewall change. Agree the access method from decision 1.
- Read 20 recent CDR rows and record which columns hold the extension, the outside number, `linkedid` and `recordingfile`.
- Check whether calls are recorded today, where files are kept, their format and size per minute.
- Today's phone does not read the `linkedid` (checked 2026-11-28 in the fork's `FreePBXCallUI.vue`). Check whether FreePBX can add it as a SIP header with a dialplan change. Ask before making that change. Until then, decision 5 matches on time.
- Confirm a private file attached to a **Call Log** plays in CRM's call activity for a **Sales User** who also has **FreePBX Agent**, and seeks in Chrome and Firefox (byte ranges, behind nginx in production).

### Phase 1: sync outside calls

- Build: settings fields, the scheduled job, decisions 2 to 6 and 9.
- Check automatically: backend tests with fake CDR rows: an outgoing desk phone call, an incoming ring group call answered by 302, a missed call, the same rows read twice (one **Call Log** each).
- Check by hand: call a test customer from a desk phone on extension 302, wait 5 minutes, and see the call on the Customer's **Calls** tab for 302's user.

### Phase 2: merge browser calls

- Build: decision 5.
- Check automatically: a test with a browser **Call Log** and a CDR row 20 seconds later: one record, duration from `billsec`.
- Check by hand: call from Desk, wait for the sync, and still see one row.

### Phase 3: recordings

- Build: decisions 8 to 8d: the SFTP fetch, the private **File**, `recording_url` on both logs, the **File** permission hook, **Listen** in the **Calls** tab.
- Check automatically: tests that the file is created once when the sync runs twice, that `recording_url` is the same on **Call Log** and **CRM Call Log**, that a user who was not on the call cannot download it, and that a **FreePBX Manager** can.
- Check by hand: play the same recorded call in the Desk **Calls** tab, on the **Call Log** form and in CRM's call activity, and seek to the middle.

## Tests

- Unit: grouping, direction, status map, matching window, run twice, permissions on recordings.
- Playwright: play a recording in the **Calls** tab (skipped without a PBX).

## Out of scope

- Live call events from the PBX (AMI). The 5 minute delay is accepted.
- Changing what FreePBX records.

## Open questions

1. How long does Frappe keep its copy of a recording (open question 3 in `README.md`)? Default: no automatic delete until a retention period is set. Copies add about 1 MB per minute of WAV to the site's backups.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Updated with your answers (Calls tab doctypes, Away follows DND both ways, recordings as private files, playable by users on the call and FreePBX Manager).
