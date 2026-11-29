# FreePBX CDR sync and recordings

Date: 2026-11-28
Status: **Built (Phases 0 to 3).** The hand checks of Phases 1 and 2 wait for a real call to an outside number.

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
| 1 | How we read the CDR | Read-only MySQL user `frappe_cdr`, allowed only `SELECT` on `asteriskcdrdb.cdr`, read with `pymysql` (already installed). MariaDB listens on `127.0.0.1` and the PBX's private IP `10.0.0.32` only. Production Frappe (`evergrolandscapers`, private IP `10.0.0.187`, same network) connects to `10.0.0.32:3306`. Dev has no private route, so it connects through an SSH tunnel (the `pbx-tunnel` user service, `127.0.0.1:13306`) with a key that can only forward ports. The app reads host and port from **FreePBX Settings** and knows nothing of the tunnel. Applied 2026-11-29 |
| 2 | Schedule | `scheduler_events` cron `*/5 * * * *`. Reads every row of each call (`linkedid`) that has a row which **ended** at or after `last_cdr_sync - 10 minutes`, then sets `last_cdr_sync` to the time the run started. Asterisk writes a row when the leg hangs up and `calldate` is its start, so a window on `calldate` would miss long calls. The overlap catches late rows and clock drift, and the `id` makes a second read harmless. The PBX writes `calldate` in UTC (`cdr_time_zone` in settings), and the sync converts it to the site's time zone |
| 3 | One call | Rows are grouped by `linkedid`, then by staff extension, so a transfer or a ring group gives one call per staff leg, with `id = "cdr-<linkedid>-<extension>"`. A call with no outside party (extension to extension, follow-me checks) is not logged |
| 4 | Direction and user | A number is an outside number when it has at least `match_digits` digits, the same rule as matching. `dst` an outside number: **Outgoing** from the extension in `cnum` (FreePBX sets it to the user's extension, also for a WebRTC device such as `99305`). `dst` short and the caller (`src`) not on a staff device: **Incoming** to the extension in `dst`. The extension's **FreePBX Telephony Agent** user is `employee_user_id`. No agent: `fallback_user` (added now, default `Administrator`) |
| 5 | Matching a browser call | By `linkedid` if the browser knows it (Phase 0), else by same extension, same match key, start within 60 seconds. A match is updated, never duplicated. No match: a new **Call Log** with the id from decision 3 |
| 6 | Status | Over a leg's rows: any `ANSWERED` row whose `lastapp` is not `VoiceMail` → **Completed**, and `billsec` of that row is the duration. Otherwise `NO ANSWER` or a voicemail row → **No Answer**, `BUSY` → **Busy**, anything else (`FAILED`, `CONGESTION`) → **Failed** |
| 7 | Unknown numbers | A call whose number matches nobody goes to spec 010 |
| 8 | Recordings: where | Read from FreePBX every time they are played, never stored in Frappe (decided 2026-11-28). `freepbx.api.recording.get_recording(call_id)` checks who may listen, then streams the file from the PBX and passes the browser's `Range` header through, so the player shows the length and can seek. The PBX address and login never reach the browser |
| 8a | Recordings: `recording_url` | **Call Log** stores `/api/method/freepbx.api.recording.get_recording?call_id=<id>`, which ERPNext's **Call Log** form already puts in an `<audio>` tag. The PBX file path from the CDR goes in the same URL: `…get_recording?call_id=<id>&file=YYYY/MM/DD/<recordingfile>` (decided 2026-11-28, no custom field). `get_recording` reads `file` from the **saved** record's `recording_url`, never from the request, and refuses any path that is not `YYYY/MM/DD/<name>.<wav|mp3|gsm>`, so a browser cannot ask for another file |
| 8b | Recordings in CRM | **CRM Call Log** stores the same URL. CRM turns any URL that is not a site file into its own proxy link `crm.integrations.api.get_recording_url?call_log_name=…`. This app overrides that method with `override_whitelisted_methods` (as it does today for `is_call_integration_enabled`): a **FreePBX** call is streamed by `get_recording`, any other medium goes to CRM's own function. CRM's **Listen** button and `AudioPlayer` then play it, with no CRM change |
| 8c | Recordings: who can play | Only the users on the call and **FreePBX Manager** (decided 2026-11-28). Checked in `get_recording` |
| 8d | Recordings: how fetched | A private Apache listener on port 8090 (`/etc/apache2/sites-available/frappe-recordings.conf`), bound to `127.0.0.1` and `10.0.0.32` only, serving `/var/spool/asterisk/monitor` behind a password, allowed from `127.0.0.1` and `10.0.0.187` only. Plain HTTP, because the traffic stays on the private network or inside the SSH tunnel, and the public certificate would not match those addresses. Apache answers byte ranges itself. Frappe fetches with `requests` (already installed), with no redirects. Format kept as the PBX writes it (WAV). Applied 2026-11-29 |
| 8e | Calls with no real number | A withheld caller (`Anonymous`, empty) is logged but never classified (spec 010). A call to a feature code (a number starting with `*`, such as the DND codes) is not logged as a call. The sync still reads DND codes for spec 006 |
| 10 | Calls before the CDR table worked | `scripts/pbx/backfill_cdr_from_csv.py`, run once on the PBX as root, loads `Master.csv` rows older than the first row Asterisk wrote into `asteriskcdrdb.cdr`, tagged `userfield = 'csv-backfill'` (removable, and a second run replaces them). `uniqueid` becomes `linkedid`, because every leg of a call shares it. `recordingfile` is the file in `/var/spool/asterisk/monitor` whose name ends in that `uniqueid`, skipping header-only 44 byte files. `cnum` stays empty, so the extension comes from `channel`. Frappe then reads them with **Last Sync** cleared once. Asked for 2026-11-29 |
| 5a | Matching records not made by the sync | Any record whose id does not start with `cdr-` can be matched: browser calls (`fpbx-…`) and calls copied from the CRM fork (12 character hashes). A fork copy was created when it was copied, so the window is on `creation` **or** `start_time`, whichever is closer |
| 11 | Call logs can't be altered | **Call Log** and **CRM Call Log** are the call history. Nobody can delete one (`on_trash` refuses), except Administrator for server-side maintenance (tests, demo data, a data fix), and then its copy on the other side is deleted too. The facts of a call (`id`, `type`, `from`, `to`, `medium`, `start_time`, `end_time`, `duration`, `status`, `recording_url`, and the owner: `employee_user_id`, or `caller` and `receiver`) can't be edited by hand (`validate` refuses). Only the app changes them, inside `app_write()`: the phone moving a call on, the CDR sync, and the mirror. Notes, outcome and links stay editable for wrap-up and spec 010. A **CRM Call Log** from another provider, such as Twilio, is not locked. Asked for 2026-11-29, so a deleted call is never brought back by the sync, and no deletes need mirroring |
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

## Phase 0 findings (2026-11-29)

Read over SSH (`AGENTS.md`, PBX shell). Nothing on the PBX was changed.

| Check | Found |
| :--- | :--- |
| Versions | FreePBX 17.0.33, Asterisk 22.11, MariaDB 10.11, Apache 2.4, Ubuntu 24.04 |
| CDR in MySQL | **`asteriskcdrdb.cdr` is empty (0 rows), and so is `cel`.** Asterisk's Adaptive ODBC backend cannot connect: no MariaDB ODBC driver is installed (`/etc/odbcinst.ini` is empty, package `odbc-mariadb` missing), and `/etc/odbc.ini` points at `/var/lib/mysql/mysql.sock`, but the socket is `/run/mysqld/mysqld.sock`. Only the CSV backend works: `/var/log/asterisk/cdr-csv/Master.csv`, 308 rows since 2026-10-16. The CSV has no `linkedid`, `recordingfile` or `cnum` columns, so it cannot replace the table |
| Columns | The table has the FreePBX 17 columns: `calldate`, `src`, `dst`, `channel`, `dstchannel`, `lastapp`, `billsec`, `disposition`, `uniqueid`, `linkedid`, `recordingfile`, `cnum`, `did`, `sequence`. Indexed on `calldate`, `linkedid`, `uniqueid`, `dst`, `dstchannel` |
| Outgoing calls | `src` holds the trunk's caller ID (`087…399`), **not** the extension. The extension is in `channel` (`PJSIP/305-000000b8`) and, once the table fills, in `cnum`. Decision 4 must read the extension from `cnum` or `channel`, not `src` |
| Incoming calls | Every inbound DID goes straight to extension 305 (`incoming`: one route, `from-did-direct,305,1`). There are no ring groups. Follow-me adds `followme-check` rows. The answering extension is in `dstchannel` (`PJSIP/305-…`) |
| Missed calls | "Log unanswered calls" is off, but a `Dial` that is not answered still writes a `NO ANSWER` row. A call that falls to voicemail writes an extra `ANSWERED` row with `lastapp = VoiceMail` and the same `linkedid` (the `uniqueid` column in the CSV). Decision 6 must treat a call whose only answered leg is `VoiceMail` as **No Answer**, not **Completed** |
| Feature codes | `*78` and `*79` (DND on and off) write `ANSWERED` rows with `dst = *78` or `*79`, as decision 8e expects |
| Recordings | 94 files, 24 MB, in `/var/spool/asterisk/monitor/YYYY/MM/DD/`. Names look like `out-<number>-305-20261129-074256-<uniqueid>.wav` and `external-305-<number>-…wav`. Format WAV, 16-bit mono 8 kHz, about 0.94 MB a minute. Some files are 44 bytes (header only, no audio) |
| `linkedid` in the browser | Possible only for calls the PBX sends to the browser, by adding a header in a pre-dial handler in `extensions_custom.conf` (empty today). An outgoing browser call would still not learn it. Kept: decision 5 matches on time, no dialplan change |
| CRM override | Upstream CRM `main` `CRMCallLog.as_dict` sends every recording that is not a site file to `crm.integrations.api.get_recording_url`. `override_whitelisted_methods` already overrides another method in the same module, so decision 8b works with no CRM change |
| Network | MariaDB listens on `127.0.0.1` only, with TLS off (`have_ssl = DISABLED`). Firewall is plain `iptables` with `netfilter-persistent` (`/etc/iptables/rules.v4`). Open to all: 22, 80, 443, 8089, 8003, 5060/udp, RTP. FreePBX's own firewall module is not installed |
| Apache | One vhost, `000-default.conf`, on 80 and 443 for `pbx.landscapers.evergro.co.za`. `ssl`, `alias`, `auth_basic` and `authn_file` are enabled. Apache runs as `asterisk`, so it can already read the recordings |
| Frappe server | Dev leaves from `105.245.24.183` behind NAT. It looks like a dynamic address, so an IP allow-list would break when it changes |

### PBX changes applied (2026-11-29, approved)

Each changed file has a `.bak-<timestamp>` copy next to it on the PBX.

| # | Change | Check |
| :--- | :--- | :--- |
| A | Installed `odbc-mariadb`. Added a `[MySQL]` driver to `/etc/odbcinst.ini`. Fixed `Socket=/run/mysqld/mysqld.sock` in `/etc/odbc.ini`. Reloaded `res_odbc`, `cdr_adaptive_odbc`, `cel_odbc` | `odbc show all` has an active connection. A 2 second `*43` test call wrote 2 CDR rows and 11 CEL rows. Calls before this stay only in `Master.csv`, not backfilled |
| B | `bind-address = 127.0.0.1,10.0.0.32` in `/etc/mysql/mariadb.conf.d/50-server.cnf`, MariaDB restarted. User `frappe_cdr` at `127.0.0.1` and `10.0.0.187`, `SELECT` on `asteriskcdrdb.cdr` only | Reads `cdr` through the tunnel, refused on `cel`. Asterisk reconnected, FreePBX modules and contacts fine |
| C | `iptables` accepts `10.0.0.187` on 3306 and 8090, saved with `netfilter-persistent` | `iptables -S INPUT` |
| D | Site `frappe-recordings` on Apache, see decision 8d. Login in `/etc/apache2/frappe-recordings.htpasswd` | Through the tunnel: no login 401, folder listing 403, `Range: bytes=0-99` 206 with 100 bytes |
| E | A tunnel-only key for dev in `~ubuntu/.ssh/authorized_keys` (`restrict,port-forwarding,permitopen` 3306 and 8090, `command="/bin/false"`) | The key cannot open a shell |

Passwords for B and D were generated on the dev server and saved in `~/.config/evergro/pbx-access.env` (outside any repo). Copy them to the password manager. Production may also need the cloud network's security list to allow `10.0.0.187` to reach `10.0.0.32` on 3306 and 8090. That was not checked, because it needs access to production.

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
- 2026-11-29: Phase 0 checked on the PBX over SSH (findings above). The CDR table is empty because Asterisk's ODBC driver is missing, so change A is needed before Phase 1. Decisions 4 and 6 need the corrections noted in the findings. Changes A to D are drafted and wait for approval, and the Frappe server's fixed IP is needed for B, C and D.
- 2026-11-29: You approved change A and asked for an SSH tunnel in place of an IP allow-list, then gave the production Frappe server's private IP (`10.0.0.187`) on the same network as the PBX. Applied A to E (table above): production reads over the private network, dev through the tunnel. Decisions 1, 2, 3, 4, 6 and 8d updated with what Phase 0 found: the extension comes from `cnum` or `dst`, not `src`; voicemail is a missed call; the window is on the end of a call; times are UTC on the PBX; ids are per staff leg; internal calls are not logged.
- 2026-11-29: Phase 1 built. `freepbx/services/cdr/` has `reader.py` (MySQL), `legs.py` (rows to one call per staff extension, plain Python) and `sync.py` (writes **Call Log**, scheduler every 5 minutes). New settings: **Call History** and **Recordings** sections, with `fallback_user` and `cdr_time_zone` (UTC). `link_call` moved from `api/call_log.py` to `services/call_log.py` so the browser and the sync link people the same way. Differences from the plan: incoming calls take the extension from `dstchannel` first, then `dst`, because a ring group's `dst` is the group number. Short numbers (fewer than `match_digits` digits) count as extensions, so a call to a short service number is not logged. Checks: 9 backend tests (outgoing desk phone call, ring group answered by one extension, voicemail as missed, read twice, fallback user, feature code and internal call skipped, withheld caller, window in PBX time, a failed call keeps `last_cdr_sync`); a run against the live PBX through the tunnel finished with no errors; the grouping rules over the PBX's 308 historic CSV rows gave 90 staff legs that match the raw rows. Hand check (call a customer from a desk phone, see it on the **Calls** tab) waits for a real call, because CDR only fills from 2026-11-29 21:03 UTC.
- 2026-11-29: Phase 2 built in `freepbx/services/cdr/browser_calls.py`. Difference from the plan: the 60 second window is on the browser record's `creation`, not `start_time`, because `advance_call` moves `start_time` to the moment the call is answered, so ringing time would push a call out of the window. Only `status`, `duration` and `end_time` come from the CDR. The browser record keeps its id, owner, links and notes. When several browser calls fit, the closest in time wins and each is used once per run. Checks: 5 backend tests (outgoing 20 seconds later, incoming, outside the window gives a new call, read twice, quick redial). With matching switched off, 4 of them fail. Hand check (call a customer from Desk, see one row after the sync) waits for a real outside call, because calls between extensions are not logged.
- 2026-11-29: Phase 3 built: `freepbx/services/recording.py` (link from the CDR file name, file read only from the saved link, stream with `Range` passed through, no cache), `freepbx/api/recording.py` (`get_recording`), the `crm.integrations.api.get_recording_url` override in `freepbx/overrides.py`, `recording_url` set by the sync on answered calls (CDR-only and merged browser calls, copied to **CRM Call Log** by the mirror), and **Listen** on the **Calls** tab, sent only to the user on the call and **FreePBX Manager**. Differences from the plan: a real link is about 150 characters, longer than **Call Log**'s Data limit of 140, so `install.py` adds a property setter that makes **Call Log** `recording_url` 255 long (no custom field). The file's folder comes from the date in its name (`-YYYYMMDD-HHMMSS-`), because FreePBX puts only the file name in `recordingfile`. Desk caps an `<audio>` at 500 px, so the player is 500 px wide, not the whole row. Checks: 11 backend tests (path from the name, tampered link refused, link stored on an answered CDR call, same link on both logs, user on the call and manager get the audio, `Range: bytes=0-99` answers 206 with 100 bytes, stranger refused by `get_recording` and by CRM's proxy, Twilio goes to CRM's own method, Calls tab hides the link); full suite 120 tests OK. Playwright `tests/e2e/recording.spec.js` passed against the live PBX. Hand check on `evergro.local` over HTTP with a real 17 second PBX recording: full file 200 (a real WAV), `Range` 0-99 and a mid-file range answer 206, stranger 403 on both `get_recording` and CRM's proxy, a forged `file` parameter is ignored. In a browser, **Listen** on the **Calls** tab and the **Call Log** form both show 0:16 and seek to the middle. CRM's call activity was checked through its proxy URL, not its screen, because the test call was not on a CRM lead.
- 2026-11-29: You asked to backfill the PBX's CSV. Decision 10 added. Backed up `cdr` to `/var/backups/asteriskcdrdb-cdr-20261129213427.sql.gz` on the PBX, then loaded 308 CSV rows (276 calls, 16 Oct to 29 Nov). Running the script twice left 308. Of the 94 recording files, 46 have audio and all 46 matched a call. The other 48 are empty 44 byte headers. Decision 5a added, because the CRM fork's 65 calls have hash ids and copy-date `creation`, so the Phase 2 matcher would have logged them twice (new test). On `evergro.local`, a sync from scratch gave 90 staff legs: 65 new `cdr-` calls and 25 matched to existing records, with no errors. 37 calls now have a recording, and all 37 links answer 206 from the PBX. The 9 other recorded calls were between extensions and are not logged. 7 fork calls with no extension cannot be matched; 4 of their users are demo users.
- 2026-11-29: Decision 11 built in `freepbx/services/call_history.py` (`app_write`, `protect_call_facts`, `prevent_delete`) and `mirror.delete_copy`. Times are compared by value, because a form sends them back as text. The e2e tests can't delete their fake calls as staff any more, so they delete them through `bench execute` as Administrator (`freepbx/tests/e2e_cleanup.py`, not whitelisted). Checks: 7 backend tests (staff can't delete either log, a hand edit of a fact is refused, the phone can still move a call on, wrap-up still saves notes, an unchanged form saves, Administrator's delete removes both copies, which fails with `delete_copy` switched off). The two mirror tests that edited facts by hand now do it inside `app_write()`. Full suite 128 tests OK. Playwright `calls-tab.spec.js` 3 passed (1 needed a retry because the shared dev server reloaded) and 1 skipped (needs the PBX). `recording.spec.js` passed. Both left no call log behind on either side.
