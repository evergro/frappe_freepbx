# FreePBX CDR sync and recordings

Date: 2026-11-28
Status: **Phase 0 checked, waiting for approval of PBX changes A to D.**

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

### Drafted PBX changes (not applied, waiting for approval)

**A. Make Asterisk write CDR to MySQL.** Without this, Phase 1 has nothing to read.

```sh
sudo apt-get install -y odbc-mariadb
# /etc/odbcinst.ini: register the driver under the name odbc.ini already uses
printf '[MySQL]\nDescription=MariaDB ODBC\nDriver=/usr/lib/x86_64-linux-gnu/odbc/libmaodbc.so\n' | sudo tee /etc/odbcinst.ini
# /etc/odbc.ini: point at the real socket
sudo sed -i 's|^Socket=/var/lib/mysql/mysql.sock|Socket=/run/mysqld/mysqld.sock|' /etc/odbc.ini
sudo asterisk -rx 'module reload res_odbc.so'
sudo asterisk -rx 'module reload cdr_adaptive_odbc.so'
sudo asterisk -rx 'module reload cel_odbc.so'
```

Check: `odbc show all` shows 1 active connection, and a test call adds rows to `asteriskcdrdb.cdr`. Calls before the fix stay only in the CSV and are not backfilled.

**B. Read-only MySQL user** (decision 1). The password comes from the password manager.

```sql
CREATE USER 'frappe_cdr'@'<frappe-ip>' IDENTIFIED BY '<password>';
GRANT SELECT ON asteriskcdrdb.cdr TO 'frappe_cdr'@'<frappe-ip>';
```

Plus `bind-address = 0.0.0.0` in `/etc/mysql/mariadb.conf.d/50-server.cnf`, a MariaDB restart, and TLS for MariaDB, because the CDR holds customers' phone numbers and would otherwise cross the internet in clear text.

**C. Firewall rule**, saved to `/etc/iptables/rules.v4`:

```sh
sudo iptables -I INPUT -p tcp -s <frappe-ip> --dport 3306 -j ACCEPT
sudo netfilter-persistent save
```

**D. Apache recordings folder**, added inside the `*:443` vhost in `000-default.conf`:

```apache
Alias /frappe-recordings /var/spool/asterisk/monitor
<Directory /var/spool/asterisk/monitor>
    Options -Indexes
    AuthType Basic
    AuthName "Recordings"
    AuthUserFile /etc/apache2/frappe-recordings.htpasswd
    <RequireAll>
        Require valid-user
        Require ip <frappe-ip>
    </RequireAll>
</Directory>
```

With `sudo htpasswd -c /etc/apache2/frappe-recordings.htpasswd frappe` and `sudo apache2ctl configtest && sudo systemctl reload apache2`. Port 443 is already open, so D needs no firewall change.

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
