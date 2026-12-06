# FreePBX specs

One file for each feature. Build in this order. Every spec has a Phase 0 that checks its assumptions on the real site and PBX before any code. Assume Frappe v15 only.

The goal of every spec is the one in `AGENTS.md`: staff call and answer anyone from the browser through FreePBX, in ERPNext or in CRM, and every call ends up in one history linked to the right person and the right staff member.

## Order

| # | Spec | Screens | Needs | Status |
| :--- | :--- | :--- | :--- | :--- |
| 001 | [Standalone app and FreePBX Telephony Agent](001-standalone-app-and-freepbx-telephony.md) | **FreePBX Telephony Agent** form | none | Done |
| 002 | [Desk softphone](002-desk-softphone.md) | Softphone card: incoming, on a call | 001 | Done |
| 003 | [Calls tab](003-calls-tab.md) | **Calls** tab on Customer, Supplier, Lead, Contact | 002 | Done |
| 004 | [Call controls and wrap-up](004-call-controls-and-wrap-up.md) | Mute, hold, keypad, notes, add task, after the call | 002 | Done |
| 005 | [Transfer](005-transfer.md) | Blind and attended transfer | 004 | Done |
| 006 | [Phone panel and availability](006-phone-panel-and-availability.md) | Navbar phone icon, Available and Away, recent calls | 002 | Done |
| 007 | [Call Log mirror](007-call-log-mirror.md) | none | 002, CRM installed | Done |
| 008 | [CRM softphone without a fork](008-crm-softphone-without-fork.md) | `/crm` with our softphone and phone panel | 007 | Done |
| 009 | [FreePBX CDR sync and recordings](009-cdr-sync-and-recordings.md) | Recording player in the **Calls** tab | 003, PBX access | Built, hand checks of real outside calls open |
| 010 | [Classify unknown numbers](010-classify-unknown-numbers.md) | **Classify this number** dialog | 009 | Done |
| 011 | [Retire the CRM fork](011-retire-crm-fork.md) | none | 008 | Done on dev |
| 012 | [Calls dashboard for the manager](012-pbx-dashboard.md) | **Calls** workspace | 006, 009, 010 | Done on dev |
| 013 | [AI receptionist](013-ai-receptionist.md) | **AI Receptionist Settings** | 009, 012, OpenAI account and PBX trunk | Phase 1 done on dev |
| 014 | [Frappe v16 migration](014-frappe-v16-migration.md) | Desk, CRM softphone | portal 056, 011 | Draft 2026-12-06 |

[`data-model.md`](data-model.md) lists every doctype, custom field and setting the specs create. Read it before you build anything that stores data.

## How to use a spec

1. Read the whole spec. Run **Phase 0** first. It records what is really on the site and the PBX.
2. Do one phase. Run its automated checks and its hand checks. Commit. Stop.
3. Tick the phase in **Progress** and note anything that differed from the plan.

## Test tools

| Level | Tool | Where |
| :--- | :--- | :--- |
| Backend | `bench run-tests` (`FrappeTestCase`) | `freepbx/tests/` and next to each doctype |
| Softphone logic | Vitest on the plain JS state machine and number cleaning. Added in spec 002 | `freepbx/public/js/**/*.test.js` |
| Flows | Playwright against `evergro.local`, with a second SIP.js client as the far end. Added in spec 002 | `tests/e2e/` |

Real calls need the PBX. A test that needs it is marked and skipped when `FREEPBX_E2E_WSS` is not set, so the backend suite runs anywhere.

## Decided on 2026-11-28

| Question | Answer |
| :--- | :--- |
| What the app is | One app, `freepbx`, that replaces the CRM fork and the planned `erpnext_telephony`. It works with ERPNext only, CRM only, or both |
| App name | Stays `freepbx`, repo `evergro/frappe_freepbx` |
| CRM without a fork | This app serves CRM's own `/crm` page with one extra script that mounts our softphone and points CRM's **Call** buttons at it (spec 008) |
| Call record | ERPNext **Call Log**. **CRM Call Log** is kept in step both ways: a call written on one side is copied to the other (spec 007). Without ERPNext, **CRM Call Log** is the record |
| Calls outside Frappe | A scheduler pulls FreePBX's CDR, so desk phone and softphone calls are logged too, linked to the user who owns the extension and to the person on the other end (spec 009) |
| Unknown numbers | The call is logged to the user, who is asked to classify the number as Lead, Customer, Supplier or Disregard. A call on an extension with no Frappe user goes to the fallback user in **FreePBX Settings** (Administrator by default) (spec 010) |
| Agent details | New doctype **FreePBX Telephony Agent**, one per user, shaped like `frappe/telephony`'s **TP Telephony Agent**. It replaces the FreePBX fields on **CRM Telephony Agent** |
| `frappe/telephony` app | Not used and not required |
| UI | The mockup at `https://claude.ai/artifact/M17tA4RYM3DUfuubjXTTWr` |
| Number matching | Last 9 digits, digits only |
| **Calls** tab | Everyone we call: Customer, Supplier, Lead and Contact. Another doctype is one more fixture row (spec 003) |
| Away | Is FreePBX Do Not Disturb. The user turns it on and off in Frappe (the phone panel dials the DND codes), and DND set on a desk phone also shows in Frappe (spec 006) |
| Recordings | Read from FreePBX on every play, never stored twice. `freepbx.api.recording.get_recording` streams them. ERPNext's **Call Log** form plays its URL directly, and CRM plays it through an override of CRM's `get_recording_url`. Only the users on the call and **FreePBX Manager** can play them (spec 009) |
| Everything lives here | Every part of the CRM phone (popup, ringtones, caller lookup, notes, tasks, recording player link) is rebuilt inside this app. Nothing calls a method that only the fork has, and CRM's own methods are used only where upstream CRM ships them (specs 002, 004, 008) |
| CDR and recordings access | A read-only MySQL user on `asteriskcdrdb`, and an HTTPS folder on the PBX's Apache, each allowed only from the Frappe server (spec 009) |
| Recording file path | Kept inside `recording_url` and read only from the saved record (spec 009) |
| Add task and notes in CRM | **Add task** makes a **CRM Task** on `/crm` and a **ToDo** in Desk. Notes mirror to CRM as an **FCRM Note** (specs 004, 007) |
| No real number | Withheld callers are logged but never classified. Feature-code calls are not logged (specs 009, 010) |
| Away after logout | Stays on. A new Frappe login makes the user **Available** (spec 006) |
| Who sees calls | Everyone who can open the record sees its calls on the **Calls** tab. Recordings stay limited (specs 003, 009) |
| Browser call id | Today's phone never learns the Asterisk `linkedid` (checked in the fork's `FreePBXCallUI.vue`). The CDR sync matches a browser call by extension, number and start time within 60 seconds (spec 009) |

## Open questions across all specs

None open across specs. PBX changes in spec 009 (MySQL grant, firewall rule, Apache folder) are drafted in its Phase 0 and applied only after you approve them.
