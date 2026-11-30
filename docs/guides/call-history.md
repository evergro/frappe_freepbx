---
title: Sync call history from FreePBX
---
Every 5 minutes the app reads FreePBX's call records (CDR) and logs each call in Frappe, so calls made or taken on a desk phone, or on a softphone outside Frappe, show on the **Calls** tab like browser calls do. This page is for the admin who sets it up.

## 1. Before you start

- FreePBX writes its CDR to MySQL. On our PBX this needed the MariaDB ODBC driver (spec 009, change A). Check on the PBX with `asterisk -rx 'odbc show all'`: it should show an active connection.
- The Frappe server can reach the PBX's database. Production uses the private IP `10.0.0.32`. A dev computer uses the SSH tunnel in [Run it locally](../development/run-locally.md).
- The read-only database login `frappe_cdr`. Its password is in the password manager.

## 2. Turn it on

1. Open **FreePBX Settings** (`/app/freepbx-settings`) and go to **Call History**.
2. Fill **Database Host** and **Database Port**: `10.0.0.32` and `3306` in production, `127.0.0.1` and `13306` on dev.
3. Fill **Database User** (`frappe_cdr`) and **Database Password**.
4. Leave **Database Name** as `asteriskcdrdb` and **PBX Time Zone** as `UTC`, the time zone our PBX writes call times in.
5. Pick the **Fallback User**. Calls on an extension that has no **FreePBX Telephony Agent** are logged to this user.
6. Tick **Sync Call History** and save.

The next run starts within 5 minutes. The first run reads every call in the CDR. Each later run reads the calls that ended since **Last Sync**, less 10 minutes, so a late row is still picked up.

## 3. What gets logged

| Call | Logged as |
| :--- | :--- |
| A staff extension calls an outside number | **Outgoing**, for the extension's user |
| An outside number calls a staff extension or a ring group | **Incoming**, one call for each extension that rang |
| Answered by a person | **Completed**, with the talk time |
| Not answered, or sent to voicemail | **No Answer** |
| Busy | **Busy** |
| Anything else that failed | **Failed** |
| A withheld number | **Incoming** from `Anonymous` |
| A feature code (`*78`, `*79`) or an extension calling another extension | Not logged |

Each call is linked to the Customer, Supplier, Lead or Contact with the same number, the same way a browser call is. A new call from a number nobody has asks its user (or the **Fallback User**) to [classify the number](classify-a-number.md). A call found only in the CDR has an **ID** like `cdr-1795938154.185-305`: the FreePBX call id, then the extension. Reading the same call twice changes nothing.

A call made or taken in the browser already has a record (**ID** `fpbx-…`), and so does a call logged by the old CRM fork. The sync finds it by the same extension, direction and number, started within 60 seconds of the CDR row, and fills in only its **Status**, **Duration** and **End Time**. The browser's record keeps its notes, outcome and links, so the call shows once. When two calls to the same number start within a minute, each CDR row goes to the closest browser call.

## 4. Call logs can't be changed

A call log is the record of a call, so:

- Nobody can delete a **Call Log** or its **CRM Call Log** copy. Delete shows **A call log is the record of a call and can't be deleted.** Administrator can still delete one from the server for maintenance, such as test data, and that deletes the copy on the other side too.
- The facts of a call can't be edited by hand: the numbers, direction, extension, times, duration, status, recording and the staff member. Only the phone and the call history sync change them. Saving a changed fact shows **A call log is the record of a call, so … can't be changed.**
- Notes, the outcome and the people a call is linked to can still be changed.

Because nothing is deleted, the sync never brings a deleted call back.

## 5. When it does not work

| You see | Fix |
| :--- | :--- |
| **Last Sync** does not move | Open **Error Log** and look for **FreePBX call history sync failed at linkedid …**. The run stops at the first call it cannot write, and reads it again next time |
| `Can't connect to MySQL server` in **Error Log** | The host or port is wrong, or on dev the tunnel is down: `systemctl --user status pbx-tunnel` |
| `Access denied for user 'frappe_cdr'` | Wrong password, or the Frappe server's address is not one the PBX allows (`127.0.0.1` through the tunnel, `10.0.0.187` in production) |
| Call times are 2 hours off | **PBX Time Zone** does not match the PBX. Check with `timedatectl` on the PBX |

> **Note:** Until 2026-11-29 FreePBX could not write its CDR database, so older calls were only in its CSV log. They were loaded into the database once with `scripts/pbx/backfill_cdr_from_csv.py` (run on the PBX as root, dry run first), and their recordings are linked. To read them again in Frappe, clear **Last Sync**: the next run reads every call.

## 6. Related pages

- [Calls tab](calls-tab.md)
- [Doctypes and fields](../reference/doctypes.md)
- [How a call works](../introduction/how-it-works.md)
