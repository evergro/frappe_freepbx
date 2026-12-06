# FreePBX for Frappe

Browser calling for Evergro Landscapers on ERPNext and Frappe CRM. Read the global rules first (`~/.claude/CLAUDE.md`). This file only says what is specific to this app. Details live in `specs/`, start at `specs/README.md`. How the app is built is in `ARCHITECTURE.md`. How to write the docs is in `DOCS.md`.

## Goal

Staff call and answer anyone (customer, supplier, lead or contact) from the browser through our FreePBX, whether they work in ERPNext Desk or in Frappe CRM. Every call, including calls made on a desk phone or a softphone outside Frappe, ends up in one call history that is linked to the right person and the right staff member.

Everything in `specs/` serves that goal.

## What it is

One Frappe app, `freepbx`, that replaces two things: our old fork of Frappe CRM (branch `freepbx` on `evergro/crm`, retired, kept as a branch) and the planned `erpnext_telephony` app. It must work on a site with ERPNext only, with CRM only, or with both.

| Where | Who | What the app adds |
| :--- | :--- | :--- |
| `/app` (ERPNext Desk) | Staff | A softphone card, a phone icon in the navbar with Available and Away, click to call on phone fields, and a **Calls** tab on Customer, Supplier, Lead and Contact |
| `/crm` (Frappe CRM) | Staff | The same softphone, loaded without changing CRM's code. CRM's own **Call** buttons use it |
| Scheduler | System | Pulls the call records (CDR) from FreePBX, links each call to a user and a person, and asks the user to classify unknown numbers |
| FreePBX | PBX | Asterisk with WebRTC (PJSIP over WSS). Not changed by this app |

The phone card looks like the old CRM fork's popup: dark, draggable, a large avatar, **Accept** and **Reject**, round mute and hang up buttons, and a minimised bar (decided 2026-11-28). The mockup at `https://claude.ai/artifact/M17tA4RYM3DUfuubjXTTWr` still sets the other screens and states (transfer, after the call, phone panel, Calls tab). Its WhatsApp tab belongs to `frappe_whatsapp`, not to this app.

## Where things are

| Thing | Value |
| :--- | :--- |
| Bench | `~/frappe-bench` (plain bench, no Docker in dev) |
| Dev site | `evergro.local` (v15 only for now) |
| Repo | GitHub `evergro/frappe_freepbx` |
| Frappe app / module | `freepbx` / `FreePBX`. The app keeps the name `freepbx` without the `evergro_` prefix |
| PBX | `pbx.landscapers.evergro.co.za`, WebSocket `wss://<domain>:8089/ws`. Test extension 305 |
| PBX shell | `ssh -i ~/.ssh/evergrolandscapers ubuntu@92.4.158.99` (Ubuntu 24.04, passwordless `sudo`). Read freely. Ask before any change, as the rules below say |
| PBX from Frappe | CDR in MySQL and recordings on a private Apache port (spec 009). Production uses the private IP `10.0.0.32`. Dev uses the `pbx-tunnel` systemd user service (`systemctl --user status pbx-tunnel`), which forwards `127.0.0.1:13306` and `127.0.0.1:18090`. Logins are in `~/.config/evergro/pbx-access.env` |
| Frontend | JS bundles with small Vue 3 components in `freepbx/public/js/`, built by `bench build --app freepbx` (spec 002). SIP.js does the WebRTC |
| API | `freepbx.api.*` (planned layout in `ARCHITECTURE.md`) |
| Specs | `specs/`. Every doctype and custom field is listed in `specs/data-model.md` |
| Docs | `docs/`, written by the rules in `DOCS.md` |

## Rules for this app

- The site is `evergro.local`. Run every bench command with `--site evergro.local`.
- Work through a spec's phases back to back: finish a phase, run its checks, commit, then start the next. Stop only when a phase needs access, a decision or a check you cannot do yourself. This overrides the global "one phase at a time" rule for this app. Do not create screens, routes, APIs or doctypes that the spec does not name.
- Another agent may work on other apps in the same bench (for example the portal), so the dev server can start and stop on its own. Do not touch its apps.
- Never require CRM. `required_apps` is `["frappe"]` only. Every CRM import sits behind `"crm" in frappe.get_installed_apps()` and every ERPNext import behind the same check for `"erpnext"`.
- Never change files in `apps/crm` or `apps/erpnext`. If CRM needs a change to work with us, that is a spec here, solved from this app.
- ERPNext **Call Log** is the call record. **CRM Call Log** is a copy kept in step by the mirror (spec 007). The FreePBX call id (`linkedid`) is the key that joins a browser call, a CDR row and both logs, so a call is never stored twice.
- **FreePBX Telephony Agent** holds each user's extension and SIP password. Do not add fields to **CRM Telephony Agent** or **User**.
- The SIP password is a Password field. It is sent only to its own user's browser, only by `get_sip_config`, and never logged.
- A number is matched on its last 9 digits after removing everything but digits, so `+27 82 555 0142` and `082 555 0142` are the same person. One function does this (`freepbx.services.numbers`).
- The user comes from the session. A method that takes a call log name checks the user was on that call or has the **FreePBX Manager** role.
- Use standard doctypes first: **Call Log**, **Telephony Call Type**, **ToDo**, **Lead**, **Contact**. A new doctype or custom field is allowed only when `specs/data-model.md` lists it with the reason no standard one works.
- Never change the PBX, its firewall, trunks or dialplan without asking first. Reading CDR is fine once access is agreed (spec 009).
- Run `python3 scripts/generate_tree.py --write` after you add or remove files, so the tree in `ARCHITECTURE.md` stays current.
- Ask when a spec is unclear. Do not guess.

## Frappe v16 (spec 056 in `portal`)

We are moving every custom app from Frappe 15 to 16 (master spec: `portal/specs/056-frappe-v16-migration.md`). Until the cutover, write code that works on both. After it, v16 only. Dev is `evergro.local` (v15); the v16 test site is `evergro-v16.local` once its Phase 2 is done.

- Tests extend `IntegrationTestCase` (they create or save documents) or `UnitTestCase` (in-memory only). Never `FrappeTestCase`. Use `frappe.in_test`, not `frappe.flags.in_test`.
- Give every `get_all`, `get_list`, `get_value` and `get_values` call whose result depends on order an explicit `order_by`. v16 sorts by `creation`, v15 by `modified`, so the default changes silently. Add a test that fails if the order flips.
- Never call `frappe.db.commit()` in a document hook or in anything a hook calls. `frappe.sendmail(now=True)` no longer commits.
- A `has_permission` hook returns `True` or `False`, never `None` or another value.
- Prefer `frappe.qb` or `get_all` with filters to raw SQL. Say in the commit message why a raw `frappe.db.sql` call is needed.
- Compare a Single doctype value as its real type (`== 1`, not `== "1"`).
- Whitelisted methods that change data accept `POST` only. Do not call `frappe.db.value_cache` or other cache internals.
- Never type a Desk URL. Desk is `/app` on v15 and `/desk` on v16; build it in one helper.
- No new classic print format and no wkhtmltopdf features. PDFs render with Chromium on v16.
- Declare any library the app imports (for example `bleach`) in the app's own dependencies. Do not rely on Frappe's.
- Dependency pins: `frappe >=15.0.0,<17.0.0` until the cutover phase. Raise the floor only there.
- Do not use an API the Frappe "Migrating to version 16" wiki lists as removed or deprecated. If you must, say so in the spec.
- The softphone loads in Desk and in Frappe CRM. Test both after any change to `doctype_js` or the CRM loader. CRM upstream must be on a v16 release (spec 014).

## Related apps

- `erpnext`: owns **Call Log**, **Telephony Call Type**, **Lead**, **Customer**, **Supplier** and the call timeline. Optional.
- `crm`: owns **CRM Call Log**, **CRM Lead**, **CRM Deal** and the `/crm` page. Optional. Runs upstream `frappe/crm` with no local changes (spec 011).
- `telephony` (`frappe/telephony`, Twilio and Exotel): not used. **FreePBX Telephony Agent** copies the shape of its **TP Telephony Agent**, nothing more.
- `frappe_whatsapp`: WhatsApp chats. Its tab sits next to our **Calls** tab, but this app does not build it.
- `evergro_core` (planned): brand tokens. Until it exists the softphone uses Frappe's own CSS variables.

## Commands

| Task | Command |
| :--- | :--- |
| Build the softphone | `bench build --app freepbx` |
| Lint | `ruff check .` and `ruff format --check .` |
| Backend tests | `bench --site evergro.local run-tests --app freepbx` |
| End-to-end tests | Playwright in `tests/e2e/` against `evergro.local` (added in spec 002) |
| After a hook change | `bench --site evergro.local migrate && bench --site evergro.local clear-cache` |
| Watch the PBX | `asterisk -rvvv`, then `pjsip show contacts` and `pjsip set logger on` (on the PBX, read only) |
