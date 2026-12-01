# Data model

Everything the app stores or reads. Standard doctypes come first. Every new doctype and custom field has a reason. Names are plain English. All are created in the `freepbx` app (module `FreePBX`) and ship in the repo, so a fresh site gets them on `bench migrate`.

## Checked on evergro.local on 2026-11-28

| Fact | Value | Why it matters |
| :--- | :--- | :--- |
| ERPNext **Call Log** naming | `autoname: field:id`, `id` is unique | The call id is the primary key. The mirror (007) and the CDR sync (009) key on it |
| ERPNext **Call Log** permissions | System Manager: read, write, create. Employee: read | Staff without System Manager cannot write. The API writes with `ignore_permissions` after its own check, and **FreePBX Agent** gets read (001) |
| ERPNext **Call Log** `before_insert` | Links a Contact and a Lead by number (exact match after `strip_number`) | We add Customer and Supplier links and last-9-digit matching on top. `deduplicate_dynamic_links` drops repeats |
| ERPNext **Call Log** `after_insert` | `trigger_call_popup` for incoming calls, only to Employees whose number matches `to` and who are scheduled in **Incoming Call Settings** | Our extension is never an Employee number, so ERPNext's own popup does not show. Phase 0 of 002 confirms |
| ERPNext timeline | `additional_timeline_content` shows linked Call Logs on every doctype | Calls show on the timeline for free. The **Calls** tab (003) is a list of the same records |
| ERPNext click to call | `erpnext/public/js/telephony.js` shows a call icon on phone fields when `frappe.phone_call.handler` is set | Desk click to call is one assignment (002) |
| **CRM Call Log** naming | `autoname: field:id`. Fields: `id`, `from`, `to`, `type`, `status`, `duration`, `start_time`, `end_time`, `recording_url`, `medium`, `telephony_medium`, `caller`, `receiver`, `note`, `reference_doctype`, `reference_docname`, `links` (Table Dynamic Link) | Most fields map one to one with Call Log for the mirror (007) |
| **CRM Call Log** `note` | A Link to **FCRM Note**, not text | Call notes are mirrored as an **FCRM Note**, the way CRM's own `add_note_to_call_log` does (007) |
| **CRM Call Log** `from`, `to` | Fieldtype **Phone**, validated | A withheld number or a PBX short code fails validation. The mirror cleans numbers the way today's `_clean_number` does (007) |
| Call Log `status` | `Ringing`, `In Progress`, `Completed`, `Failed`, `Busy`, `No Answer`, `Queued`, `Canceled`. No `Initiated` | An outgoing call starts as **Queued** on Call Log and **Initiated** on CRM Call Log (002, 007) |
| ERPNext `add_call_summary_and_call_type` | Sets `type_of_call` but saves the summary as a Comment, not in `summary` | Not reused. `save_wrap_up` writes both fields itself (004) |
| Python libraries in the bench | `pymysql` yes, `paramiko` no | Reading the CDR needs nothing new. SFTP would need a new dependency (009) |
| **CRM Call Log** permissions | System Manager, Sales Manager, Sales User | |
| `/crm` page | `crm/www/crm.html` loads only CRM's built bundle and writes `boot` as data | No hook for an outside script. Spec 008 serves the page from this app |

## Standard doctypes the app reads or writes

| Doctype | Used for | Access |
| :--- | :--- | :--- |
| `Call Log` (ERPNext) | The call record when ERPNext is installed. `id`, `from`, `to`, `type`, `status`, `start_time`, `end_time`, `duration`, `recording_url`, `medium` (the extension), `employee_user_id` (the staff user on our side, both directions), `summary` (notes), `type_of_call` (outcome), `links` (the person) | Create and update through `freepbx.services.call_log` |
| `Telephony Call Type` (ERPNext) | The outcome picked after the call: **Quote requested**, **Schedule confirmed**, **Needs a call back**, **No action**. Created in `after_migrate` only when ERPNext is installed, not as a fixture, so a CRM-only site still installs | Read |
| `CRM Call Log` (CRM) | The mirror of Call Log, or the record when ERPNext is not installed | Create and update through `freepbx.services.mirror` |
| `Contact`, `Lead`, `Customer`, `Supplier` | The person on the other end, found by phone number | Read. Create only from **Classify this number** (010) |
| `CRM Lead`, `CRM Deal` | The person on the other end in CRM | Read |
| `ToDo` | Asks a user to classify an unknown number (010) and backs **Add task** in Desk (004) | Create |
| `CRM Task` (CRM) | Backs **Add task** on `/crm` (004) | Create |
| `FCRM Note` (CRM) | The mirror of a call's notes, linked from **CRM Call Log** `note` (007) | Create and update |
| `User` | The staff member on a call | Read |
| `Employee` | Not used. ERPNext's `call_received_by` stays empty because staff are matched by extension, not Employee number | None |

## New doctypes

| Doctype | Kind | Why no standard doctype works | Spec |
| :--- | :--- | :--- | :--- |
| `FreePBX Settings` | Single (exists today) | PBX connection and dialing rules have no standard home | Today, 009, 010 |
| `FreePBX Telephony Agent` | Normal, one per user | **CRM Telephony Agent** exists only with CRM, and ERPNext has no per-user telephony record. Shape copied from `frappe/telephony`'s **TP Telephony Agent** | 001 |
| `FreePBX Transfer Target` | Child of FreePBX Settings | A list of ring groups needs rows. Nothing standard holds PBX numbers | 005 |
| `FreePBX Call Classification` | Normal, one per unknown number | A ToDo cannot remember that a number was disregarded, so later calls from it would ask again | 010 |
| `AI Receptionist Settings` | Single | The AI's persona, OpenAI key, webhook secret, which calls it answers and its spending cap. Nothing standard holds them, and **FreePBX Settings** is the PBX connection | 013 |

### FreePBX Settings (today, and additions)

| Field | Type | Notes | Spec |
| :--- | :--- | :--- | :--- |
| `enabled` | Check | | Today |
| `pbx_domain` | Data | `pbx.landscapers.evergro.co.za` | Today |
| `wss_url` | Data | Fills itself as `wss://<domain>:8089/ws` | Today |
| `stun_server` | Data | Default `stun:stun.l.google.com:19302` | Today |
| `country_code`, `national_prefix`, `international_prefix` | Data | `27`, `0`, `00` | Today |
| `match_digits` | Int | Default 9. How many trailing digits identify a number | 002 |
| `confirm_before_calling` | Check | Default on. Asks before a click on a `tel:` link or call icon starts a call. A patch stores the default on existing sites | 002 |
| `fallback_user` | Link User | Default `Administrator`. Gets calls on extensions with no Frappe user | 009, 010 |
| `cdr_sync_enabled` | Check | | 009 |
| `cdr_host`, `cdr_port`, `cdr_database`, `cdr_user` | Data, Int, Data, Data | Read-only access to `asteriskcdrdb`. Production: `10.0.0.32`, `3306`. Dev: the SSH tunnel, `127.0.0.1`, `13306` | 009 |
| `cdr_password` | Password | Stored encrypted, never logged | 009 |
| `cdr_time_zone` | Data | Default `UTC`. The time zone the PBX writes `calldate` in | 009 |
| `last_cdr_sync` | Datetime, read only | The sync reads from here with a 10 minute overlap | 009 |
| `recording_base_url` | Data | The PBX's private recordings listener. Production `http://10.0.0.32:8090/`, dev `http://127.0.0.1:18090/` | 009 |
| `recording_user`, `recording_password` | Data, Password | The Apache login for that folder. The password is stored encrypted | 009 |
| `transfer_targets` | Table **FreePBX Transfer Target** (`label`, `number`) | Ring groups offered in **Transfer**, for example **Sales queue**. Config, so not hard-coded | 005 |
| `dnd_toggle_code` | Data | Default `*76`. Never dialed: FreePBX names each user's DND hint after it (`*76305`), and the phone subscribes to that hint (decision 12 of 006) | 006 |
| `dnd_on_code`, `dnd_off_code` | Data | Defaults `*78`, `*79`, the **DND Activate** and **DND Deactivate** codes on our FreePBX (`*76` there is the toggle, never used). Dialed when a user picks **Away** or **Available** | 006 |

### FreePBX Telephony Agent

Named by `user`. Replaces the custom fields on **CRM Telephony Agent**.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `user` | Link User, unique | The staff member |
| `user_name` | Data, fetched from `user.full_name` | |
| `enabled` | Check | Default on. Off means the browser does not register |
| `extension` | Data, unique | Digits only, 2 to 8 long, for example `305` |
| `extension_password` | Password | The extension's SIP secret from FreePBX |
| `call_receiving_device` | Select `Computer`, `Phone` | Copied from TP Telephony Agent. **Computer**: the browser registers. **Phone**: only the desk phone rings, and calls are still logged by the CDR sync |
| `availability` | Select `Available`, `Away` | Default `Available`. Set from the phone panel (006) |
| `availability_reset_on` | Date, read only | The day **Away** was last reset to **Available**. Cleared on login, so the next connection resets it (006) |

### FreePBX Call Classification

| Field | Type | Notes |
| :--- | :--- | :--- |
| `number` | Data, unique | Last `match_digits` digits |
| `display_number` | Data | As FreePBX gave it |
| `user` | Link User | Who must classify it: the user on the first call, or `fallback_user` |
| `status` | Select `Open`, `Classified`, `Disregarded` | |
| `classified_as` | Select `Lead`, `Customer`, `Supplier` | |
| `reference_doctype`, `reference_name` | Link DocType, Dynamic Link | The record that was created or picked |

Call Logs for the number link to the classification through their `links` table until it is classified, then to the new record.

## Custom fields on standard doctypes

| Doctype | Field | Type | Why | Spec |
| :--- | :--- | :--- | :--- | :--- |
| `Customer`, `Supplier`, `Lead`, `Contact` | `custom_calls_tab` | Tab Break, label **Calls** | Frappe v15 forms have no API to add a tab from JS. A Tab Break is the standard way. Created in `after_migrate` with `create_custom_fields` only when ERPNext is installed, because Customer, Supplier and Lead do not exist without it | 003 |
| `Customer`, `Supplier`, `Lead`, `Contact` | `custom_calls_html` | HTML | Holds the call list the form script draws | 003 |
| `Call Log` | `custom_transcript` | Long Text, read only | The AI call's transcript. `summary` holds the short summary and staff notes (004) | 013 |
| `Call Log` | `custom_ai_cost` | Float, read only | What the AI call cost in USD, added up for the monthly cap. Created in `after_migrate` only with ERPNext | 013 |

Apart from spec 013's two fields, no custom field on **Call Log** or **CRM Call Log**: the mirror and the CDR sync key on the standard `id`, and the recording file path is kept inside `recording_url` (spec 009 decision 8a). A real link is about 150 characters, longer than **Call Log**'s Data limit of 140, so a property setter makes **Call Log** `recording_url` 255 long. **CRM Call Log**'s is Small Text and needs nothing.

## Removed

| Doctype | Field or setting | Removed in | Data moves to |
| :--- | :--- | :--- | :--- |
| `CRM Telephony Agent` | `freepbx_section`, `freepbx_extension`, `freepbx_password` | 001 (after the patch copies them). | **FreePBX Telephony Agent** |
| `CRM Telephony Agent` | Option `FreePBX` on `default_medium` | 008 (patch `remove_crm_freepbx_medium` removes our option and clears saved values where CRM itself does not list it) | Not needed: our softphone handles CRM's **Call** buttons |

## Roles

| Role | Who | Can |
| :--- | :--- | :--- |
| `FreePBX Agent` | Staff with an extension | Read their own **FreePBX Telephony Agent**, read **Call Log** (a permission row added in `after_migrate` when ERPNext is installed), use the softphone API |
| `FreePBX Manager` | Admin | Everything on this app's doctypes, see and play every call, classify any number, read **Call Log** (a permission row added in `after_migrate`, spec 012) and open the **Calls** workspace |

## Calls dashboard (spec 012)

No doctype or field. The **Calls** workspace, its **Number Card**s, **Dashboard Chart**s and script reports are standard records shipped as JSON in `freepbx/freepbx/` (`workspace`, `number_card`, `dashboard_chart`, `report`). They read **Call Log**, **FreePBX Telephony Agent**, **FreePBX Call Classification**, **FreePBX Settings** and **Error Log**.

The app's **Module Def** is `FreePBX`, the same as every doctype's module (`modules.txt`). It was `Freepbx` until the patch `rename_module_def`, which hid the module's workspace from everyone without the Workspace Manager role.

## AI receptionist (spec 013)

**AI Receptionist Settings** fields are listed in spec 013 **Data**. Each webhook event is a standard **Integration Request** (service **OpenAI Realtime**, `request_id` the `webhook-id`). An AI call's **Call Log** `id` is `ai-<OpenAI call id>`.

## The call id

One call has one `id` in Call Log and CRM Call Log.

- A call started in the browser gets `id = "fpbx-" + frappe.generate_hash(length=12)` when the call starts.
- A call found only in the CDR gets `id = "cdr-<linkedid>-<extension>"`, one per staff leg (spec 009 decision 3).
- The CDR sync never changes an `id`. It matches a CDR row to a browser call by extension, number and start time within 60 seconds (or by `linkedid` if Phase 0 of 009 finds the browser can learn it), then fills `recording_url`, `duration` and status from the CDR.
