# Architecture

How the FreePBX app is built. Each section says what exists **today** and what a spec **plans**. When this file and the code disagree, the code is right: fix this file in the same commit.

## Overview

The app puts a WebRTC softphone in the browser of every staff user who has an extension. The browser registers with FreePBX over a secure WebSocket (SIP.js), so audio goes straight between the browser and the PBX. Frappe only hands out each user's SIP details, writes the call record, links it to the right person, and later reconciles it against FreePBX's own call records (CDR).

**Today:** the app needs only Frappe (`required_apps = ["frappe"]`). Each user's extension lives on **FreePBX Telephony Agent**. The softphone lives in this app and works in ERPNext Desk and in upstream Frappe CRM, which runs unchanged (the old fork `evergro/crm`, branch `freepbx`, is retired by spec 011 and kept only as a branch). Calls are written to **Call Log** and mirrored to **CRM Call Log** when CRM is installed.

## Boundaries

| Question | Answer |
| :--- | :--- |
| Can it be installed alone? | Yes, it needs only Frappe (001). ERPNext and CRM are each optional, and installing this app never installs either |
| Needs | Frappe v15. A FreePBX with WebRTC extensions |
| Frappe versions | v15 only for now |
| Touches Desk (`/app`) | Navbar phone icon and panel, softphone card, click to call, **Calls** tab (002 to 006) |
| Touches `/crm` | Yes (008): serves CRM's own page with our phone added. No CRM file changes |
| Used by | Nothing. Other apps may read **Call Log** |

## How a call flows

```text
Browser (Desk /app or CRM /crm)
  │  softphone.bundle.js  (SIP.js user agent, one per tab)
  │
  ├── POST freepbx.api.softphone.get_sip_config      → own extension, password, WSS URL
  ├── SIP REGISTER / INVITE over wss://pbx:8089/ws   → FreePBX (Asterisk PJSIP)
  │      audio: DTLS-SRTP, browser ⇄ PBX directly
  ├── POST freepbx.api.call_log.start_call           → Call Log (Ringing / Initiated)
  ├── POST freepbx.api.call_log.update_call          → In Progress, Completed, No Answer …
  └── POST freepbx.api.call_log.save_wrap_up         → outcome (Telephony Call Type) and notes
                                                          │
Call Log (ERPNext) ──on_update──▶ CRM Call Log (mirror, when CRM is installed)   spec 007
                                                          ▲
Scheduler (every 5 min) ── reads FreePBX CDR ─────────────┘                      spec 009
   recording_url → /api/method/freepbx.api.recording.get_recording?call_id=…
   (streamed from the PBX on every play; CRM's get_recording_url is overridden to use it)
   matches extension → user, number → Contact / Lead / Customer / Supplier
   unknown number → ToDo for the user: Lead, Customer, Supplier or Disregard    spec 010
```

## Frontend

| Layer | Where | What it does | Status |
| :--- | :--- | :--- | :--- |
| Softphone core | `freepbx/public/js/softphone/` | `phone.js` (SIP.js user agent, register, call, hang up, write the call record in order), `status.js` (status order, SIP result to status), `numbers.js` (dial string), `caller.js` (caller line from the PBX name and the match), `tab_lock.js` (one tab holds the phone), `tones.js` (ringback, ringtone), `availability.js` (the navbar dot colour, and dialing a DND feature code), `dnd_watch.js` (follows DND set on a desk phone through the PBX's `*76<ext>` hint). No Desk or CRM code | Today (002) |
| Desk UI | `freepbx/public/js/desk/` | `SoftphoneCard.vue`: the card at the bottom right. `mobile_call_button.js`: the call icon on Customer and Supplier **Mobile No** (`doctype_js`). `calls_tab.js`: the **Calls** tab on Customer, Supplier, Lead and Contact (`doctype_js`). `PhonePanel.vue`: the phone icon in the navbar with its dot (`softphone/availability.js`), the dial pad and recent calls (006). The page passes how to open a recent call and show its date, so `/crm` uses it too (008). Click to call elsewhere is ERPNext's own icon, through `frappe.phone_call.handler` | Today |
| CRM bridge | `freepbx/public/js/crm/` | `request.js` (Frappe's API through `fetch` with CRM's CSRF token), `alert.js` (our messages, since CRM's toasts are inside its bundle), `crm_app.js` (waits for CRM's Vue app). `start_phone.js` starts the same phone and card in Desk and on `/crm`. `bridge.js` points CRM's **Make a Call** buttons at the phone through `setMakeCall` on CRM's `crm-global` store, `phone_panel.js` puts the phone panel in CRM's header, `format_date.js` shows a recent call's time | Today (008) |
| Bundles | `softphone.bundle.js` (every Desk page, through `app_include_js`, under 1 KB) asks `get_sip_config` once and, only for a user with an extension, loads `phone.bundle.js` (SIP.js, Vue, the card) with `frappe.require`. `crm_softphone.bundle.js` and `crm_softphone_theme.bundle.css` (Desk's size tokens, which CRM's theme lacks) on `/crm`, added only for a user with an extension. Frappe's build puts Vue styles in with `frappe.dom.set_style`, so the CRM page defines that one function first | Today |

The softphone core has no Desk or CRM code in it, so one place fixes a call bug in both UIs. Colours come from Frappe's CSS variables (`--primary`, `--red-500` …), never hard-coded, until `evergro_core` has brand tokens.

## Backend

| Part | Where | What it does | Status |
| :--- | :--- | :--- | :--- |
| Hooks | `freepbx/hooks.py` | Includes, doc events, scheduler, page override | Today: `scheduler_events` (the CDR sync every 5 minutes, 009), `page_renderer` for `/crm` (008), CRM override, role fixtures, permission hooks, `app_include_js`, `doctype_js` for Customer and Supplier, `boot_session` (`freepbx/boot.py` sets `freepbx_has_phone`), `on_login` (clears the daily **Available** reset, 006) |
| API | `freepbx/api/softphone.py` (`get_sip_config`, which also lists the call outcomes and the DND codes, `get_transfer_targets` and `set_availability`), `freepbx/api/call_log.py` (`start_call`, `update_call`, `save_wrap_up`, `add_task`, `get_calls`, `get_my_recent_calls`). The old fork paths `freepbx.api.get_sip_config`, `create_call_log` and `update_call_log` were removed in 011 | Today |
| API | `freepbx/api/recording.py` (`get_recording`, 009), `freepbx/api/classification.py` (`disregard_number`, `classify_number`, `find_records`, 010) | Thin whitelisted methods | 009, 010 |
| Services | `freepbx/services/` | Today: `apps.py` (is ERPNext or CRM installed), `call_log.py` (create, link, check who may change it, advance, notes and outcome), `numbers.py` (last `match_digits` digits), `parties.py` (`find_parties`: number to Contact, Lead, Customer, Supplier), `calls_tab.py` (the tab's custom fields and `get_calls`), `tasks.py` (**Add task**: a ToDo or a CRM Task), `transfer.py` (the transfer targets), `recent_calls.py` (the phone panel's last calls), `availability.py` (**Available** and **Away**, the DND codes, the daily reset), `mirror.py` (keeps **Call Log** and **CRM Call Log** in step both ways with the same id, 007), `recording.py` (recording links and streaming from the PBX, 009), `call_history.py` (call logs can't be deleted or have their facts edited by hand, 009), `cdr/` (the CDR sync: `reader.py` reads MySQL, `legs.py` groups rows into calls, `sync.py` writes them, 009). `classification.py` (ask once per unknown number, disregard, 010), `classify_records.py` (make the Lead, Customer or Supplier and link the number's calls, 010) | Today (001 to 010) |
| Install | `freepbx/install.py` | Adds the **FreePBX** option to **CRM Call Log** `telephony_medium`, only when CRM is installed. With ERPNext: the **Calls** tab fields, read on **Call Log** for agents, and the four starting **Telephony Call Type** records | Today. The option on **CRM Telephony Agent** `default_medium` was removed in 008 |
| CRM page | `freepbx/crm_page.py` | A `page_renderer` for the endpoint `crm` (CRM's route rule maps every `/crm/...` to it). Renders CRM's page with CRM's own `TemplatePage` and adds our script before `</body>`. Not a `www/crm.py`, which would clash with CRM's | Today (008) |

## DocTypes

### Owned by this app

| DocType | Kind | Status |
| :--- | :--- | :--- |
| `FreePBX Settings` | Single: domain, WSS URL, STUN, dialing rules, transfer targets, DND codes | Today. Grows in 009 and 010 |
| `FreePBX Telephony Agent` | One per user: extension, password, availability | Today (001) |
| `FreePBX Call Classification` | One per unknown number the user must classify | Planned 010 |

Fields and reasons are in [`specs/data-model.md`](specs/data-model.md).

### Standard doctypes used

| DocType | Owner app | Used for |
| :--- | :--- | :--- |
| `Call Log` | ERPNext | The call record (planned). Links to Contact, Lead, Customer, Supplier through its `links` table |
| `Telephony Call Type` | ERPNext | The call outcome picked after the call |
| `CRM Call Log` | CRM | The call record without ERPNext. With ERPNext, a mirror of Call Log (007) |
| `ToDo` | Frappe | **Add task** on a call (004). Planned: assigns an unknown number to the user who took the call (010) |
| `CRM Task` | CRM | **Add task** on a site without ERPNext (004) |
| `Contact`, `Lead`, `Customer`, `Supplier`, `CRM Lead`, `CRM Deal` | Frappe, ERPNext, CRM | The person on the other end |

### Edits to standard doctypes

| DocType | Change | Why | Status |
| :--- | :--- | :--- | :--- |
| `CRM Call Log` | `telephony_medium` gets option `FreePBX` | Mark our calls | Today. Kept |

## Hooks, routes and API

### Whitelisted methods

**Today:** `freepbx.api.softphone.get_sip_config`, `get_transfer_targets` and `set_availability`, `freepbx.api.call_log.start_call`, `update_call`, `save_wrap_up`, `add_task`, `get_calls` and `get_my_recent_calls`. `freepbx.api.recording.get_recording` streams a recording from the PBX (009). `freepbx.api.classification.disregard_number`, `classify_number` and `find_records` answer the question about an unknown number (010). `freepbx.overrides.is_call_integration_enabled` overrides CRM's method to add a `freepbx` flag, and `freepbx.overrides.get_recording_url` overrides CRM's recording proxy for FreePBX calls (009). **Planned:** listed in [`docs/reference/api.md`](docs/reference/api.md) as each spec adds them.

### Scheduled jobs and doc events

**Today:** `freepbx.services.cdr.sync.sync_calls` runs every 5 minutes (cron `*/5 * * * *`) when **Sync Call History** is on. It reads FreePBX's CDR over MySQL (`services/cdr/reader.py`), turns the rows into one call per staff extension (`services/cdr/legs.py`, plain Python) and writes each as a **Call Log** with id `cdr-<linkedid>-<extension>`, unless `services/cdr/browser_calls.py` finds the browser's own record of the call, which it then fills in (009). `on_login` clears `availability_reset_on`, so the next connection makes the user **Available** (006). The **FreePBX Telephony Agent** controller checks the extension. `validate` and `on_trash` on **Call Log** and **CRM Call Log** keep the call history unchanged: `freepbx.services.call_history.protect_call_facts` refuses hand edits to a call's facts, and `prevent_delete` refuses deletes except by Administrator, after which `mirror.delete_copy` deletes the other side's copy (009). `on_update` on **Call Log** copies it to **CRM Call Log** (`freepbx.services.mirror.copy_to_crm`), `on_update` on **CRM Call Log** copies it back (`copy_to_erpnext`), and `on_update` on **FCRM Note** copies a call note edited in CRM to the Call Log's summary (`copy_note_to_erpnext`). A copy sets `frappe.flags.freepbx_mirroring`, so the copy's own event does not copy it back (007).

## Security

- The user comes from the session. `get_sip_config` returns only the caller's own extension and password.
- A call log can be changed only by the user who was on the call, or by a **FreePBX Manager**.
- The SIP password is a Password field, read with `get_password` inside the server, never logged.
- The CDR database password is a Password field, never in the repo (009).
- Recordings stay on the PBX. `get_recording` streams them only to the users on the call and **FreePBX Manager**, and the PBX address never reaches the browser (009).
- Browsers allow the microphone only on HTTPS or `localhost`. The WSS URL must start with `wss://`.

## File tree

Generated by `python3 scripts/generate_tree.py --write`. Do not edit by hand.

<!-- tree:start -->
```text
freepbx/
├── docs/
│   ├── development/
│   │   ├── first-contribution.md
│   │   └── run-locally.md
│   ├── guides/
│   │   ├── after-a-call.md
│   │   ├── ai-receptionist.md
│   │   ├── call-history.md
│   │   ├── calls-dashboard.md
│   │   ├── calls-tab.md
│   │   ├── classify-a-number.md
│   │   ├── during-a-call.md
│   │   ├── make-a-call-in-crm.md
│   │   ├── make-a-call.md
│   │   ├── phone-panel.md
│   │   ├── set-up-an-extension.md
│   │   ├── take-a-call.md
│   │   └── transfer-a-call.md
│   ├── images/
│   │   └── guides/
│   │       ├── ai-receptionist-settings-dark.webp
│   │       ├── ai-receptionist-settings-light.webp
│   │       ├── calls-dashboard-agents-dark.webp
│   │       ├── calls-dashboard-agents-light.webp
│   │       ├── calls-dashboard-charts-dark.webp
│   │       ├── calls-dashboard-charts-light.webp
│   │       ├── calls-dashboard-dark.webp
│   │       ├── calls-dashboard-fixed-light.webp
│   │       ├── calls-dashboard-light.webp
│   │       ├── calls-tab-crm-call-dark.webp
│   │       ├── calls-tab-crm-call-light.webp
│   │       ├── calls-tab-dark.webp
│   │       ├── calls-tab-light.webp
│   │       ├── calls-tab-listen-dark.webp
│   │       ├── calls-tab-listen-light.webp
│   │       ├── classification-dialog-dark.webp
│   │       ├── classification-dialog-light.webp
│   │       ├── crm-call-button-dark.webp
│   │       ├── crm-call-button-light.webp
│   │       ├── crm-call-confirm-dark.webp
│   │       ├── crm-call-confirm-light.webp
│   │       ├── crm-lead-call-dark.webp
│   │       ├── crm-lead-call-light.webp
│   │       ├── crm-phone-panel-dark.webp
│   │       ├── crm-phone-panel-light.webp
│   │       ├── crm-softphone-dark.webp
│   │       ├── crm-softphone-light.webp
│   │       ├── customer-call-icon-dark.webp
│   │       ├── customer-call-icon-light.webp
│   │       ├── phone-panel-dark.webp
│   │       ├── phone-panel-light.webp
│   │       ├── settings-transfer-targets-dark.webp
│   │       ├── settings-transfer-targets-light.webp
│   │       ├── softphone-add-task-dark.webp
│   │       ├── softphone-add-task-light.webp
│   │       ├── softphone-after-call-dark.webp
│   │       ├── softphone-after-call-light.webp
│   │       ├── softphone-attended-transfer-dark.webp
│   │       ├── softphone-attended-transfer-light.webp
│   │       ├── softphone-classify-dark.webp
│   │       ├── softphone-classify-light.webp
│   │       ├── softphone-incoming-dark.webp
│   │       ├── softphone-incoming-light.webp
│   │       ├── softphone-matched-customer-dark.webp
│   │       ├── softphone-matched-customer-light.webp
│   │       ├── softphone-on-hold-dark.webp
│   │       ├── softphone-on-hold-light.webp
│   │       ├── softphone-other-tab-dark.webp
│   │       ├── softphone-other-tab-light.webp
│   │       ├── softphone-transfer-dark.webp
│   │       ├── softphone-transfer-light.webp
│   │       ├── tel-link-confirm-dark.webp
│   │       ├── tel-link-confirm-light.webp
│   │       ├── telephony-agent-form-dark.webp
│   │       └── telephony-agent-form-light.webp
│   ├── introduction/
│   │   ├── how-it-works.md
│   │   └── what-is-the-app.md
│   ├── reference/
│   │   ├── api.md
│   │   └── doctypes.md
│   └── index.md
├── freepbx/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── ai_receptionist.py
│   │   ├── call_log.py
│   │   ├── classification.py
│   │   ├── dashboard.py
│   │   ├── recording.py
│   │   └── softphone.py
│   ├── config/
│   │   └── __init__.py
│   ├── fixtures/
│   │   └── role.json
│   ├── freepbx/
│   │   ├── dashboard_chart/
│   │   │   ├── busiest_hours/
│   │   │   ├── calls_by_status_this_month/
│   │   │   ├── calls_per_agent/
│   │   │   ├── calls_per_day/
│   │   │   └── missed_calls_per_day/
│   │   ├── doctype/
│   │   │   ├── ai_receptionist_settings/
│   │   │   ├── freepbx_call_classification/
│   │   │   ├── freepbx_settings/
│   │   │   ├── freepbx_telephony_agent/
│   │   │   ├── freepbx_transfer_target/
│   │   │   └── __init__.py
│   │   ├── number_card/
│   │   │   ├── agents_available/
│   │   │   ├── agents_away/
│   │   │   ├── ai_calls_this_month/
│   │   │   ├── ai_spend_this_month/
│   │   │   ├── answered_today/
│   │   │   ├── average_answer_time_this_week/
│   │   │   ├── average_talk_time_this_week/
│   │   │   ├── calls_this_month/
│   │   │   ├── calls_this_week/
│   │   │   ├── calls_today/
│   │   │   ├── incoming_today/
│   │   │   ├── last_call_sync/
│   │   │   ├── missed_this_month/
│   │   │   ├── missed_this_week/
│   │   │   ├── missed_today/
│   │   │   ├── not_called_back/
│   │   │   ├── numbers_to_classify/
│   │   │   ├── outgoing_today/
│   │   │   ├── recordings_this_month/
│   │   │   └── sync_errors_today/
│   │   ├── report/
│   │   │   ├── calls_by_hour/
│   │   │   ├── calls_per_agent/
│   │   │   ├── missed_calls_to_return/
│   │   │   └── __init__.py
│   │   ├── workspace/
│   │   │   └── calls/
│   │   └── __init__.py
│   ├── patches/
│   │   ├── v0_2/
│   │   │   ├── __init__.py
│   │   │   ├── move_agents_to_freepbx_telephony_agent.py
│   │   │   ├── remove_crm_agent_fields.py
│   │   │   ├── set_confirm_before_calling.py
│   │   │   └── set_dnd_codes.py
│   │   ├── v0_3/
│   │   │   ├── __init__.py
│   │   │   ├── copy_crm_call_logs_to_call_log.py
│   │   │   └── remove_crm_freepbx_medium.py
│   │   ├── v0_4/
│   │   │   ├── __init__.py
│   │   │   └── rename_module_def.py
│   │   └── __init__.py
│   ├── public/
│   │   ├── css/
│   │   │   └── crm_softphone_theme.bundle.css
│   │   └── js/
│   │       ├── crm/
│   │       ├── desk/
│   │       ├── softphone/
│   │       ├── crm_softphone.bundle.js
│   │       ├── phone.bundle.js
│   │       ├── softphone.bundle.js
│   │       └── start_phone.js
│   ├── services/
│   │   ├── cdr/
│   │   │   ├── __init__.py
│   │   │   ├── browser_calls.py
│   │   │   ├── legs.py
│   │   │   ├── reader.py
│   │   │   └── sync.py
│   │   ├── __init__.py
│   │   ├── ai_call_session.py
│   │   ├── ai_message.py
│   │   ├── ai_receptionist.py
│   │   ├── apps.py
│   │   ├── availability.py
│   │   ├── call_history.py
│   │   ├── call_log.py
│   │   ├── call_stats.py
│   │   ├── calls_tab.py
│   │   ├── classification.py
│   │   ├── classify_records.py
│   │   ├── mirror.py
│   │   ├── numbers.py
│   │   ├── openai_realtime.py
│   │   ├── parties.py
│   │   ├── recent_calls.py
│   │   ├── recording.py
│   │   ├── tasks.py
│   │   └── transfer.py
│   ├── templates/
│   │   ├── includes/
│   │   ├── pages/
│   │   │   └── __init__.py
│   │   └── __init__.py
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── demo_data.py
│   │   ├── e2e_cleanup.py
│   │   ├── test_ai_call_session.py
│   │   ├── test_ai_receptionist.py
│   │   ├── test_availability.py
│   │   ├── test_backfill.py
│   │   ├── test_call_history.py
│   │   ├── test_call_log.py
│   │   ├── test_call_reports.py
│   │   ├── test_call_stats.py
│   │   ├── test_calls_tab.py
│   │   ├── test_cdr_sync.py
│   │   ├── test_classification.py
│   │   ├── test_crm_page.py
│   │   ├── test_dashboard.py
│   │   ├── test_dashboard_lists.py
│   │   ├── test_e2e_cleanup.py
│   │   ├── test_mirror.py
│   │   ├── test_move_agents.py
│   │   ├── test_parties.py
│   │   ├── test_recent_calls.py
│   │   ├── test_recording.py
│   │   ├── test_remove_crm_agent_fields.py
│   │   ├── test_remove_crm_freepbx_medium.py
│   │   ├── test_softphone.py
│   │   ├── test_tasks.py
│   │   └── test_transfer.py
│   ├── www/
│   ├── __init__.py
│   ├── boot.py
│   ├── crm_page.py
│   ├── hooks.py
│   ├── install.py
│   ├── modules.txt
│   ├── overrides.py
│   └── patches.txt
├── scripts/
│   ├── pbx/
│   │   └── backfill_cdr_from_csv.py
│   └── generate_tree.py
├── specs/
│   ├── 001-standalone-app-and-freepbx-telephony.md
│   ├── 002-desk-softphone.md
│   ├── 003-calls-tab.md
│   ├── 004-call-controls-and-wrap-up.md
│   ├── 005-transfer.md
│   ├── 006-phone-panel-and-availability.md
│   ├── 007-call-log-mirror.md
│   ├── 008-crm-softphone-without-fork.md
│   ├── 009-cdr-sync-and-recordings.md
│   ├── 010-classify-unknown-numbers.md
│   ├── 011-retire-crm-fork.md
│   ├── 012-pbx-dashboard.md
│   ├── 013-ai-receptionist.md
│   ├── _template.md
│   ├── data-model.md
│   └── README.md
├── test-results/
│   └── .last-run.json
├── tests/
│   └── e2e/
│       ├── calls-tab.spec.js
│       ├── classify.spec.js
│       ├── click-to-call.spec.js
│       ├── crm-softphone.spec.js
│       ├── far_end.js
│       ├── helpers.js
│       ├── incoming-call.spec.js
│       ├── phone-panel.spec.js
│       ├── README.md
│       ├── recording.spec.js
│       ├── transfer.spec.js
│       └── wrap-up.spec.js
├── .editorconfig
├── .eslintrc
├── .gitignore
├── .pre-commit-config.yaml
├── AGENTS.md
├── ARCHITECTURE.md
├── CLAUDE.md
├── DOCS.md
├── license.txt
├── package.json
├── playwright.config.js
├── pyproject.toml
├── README.md
├── vitest.config.js
└── yarn.lock
```
<!-- tree:end -->
