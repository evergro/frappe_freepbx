# Calls tab

Date: 2026-11-28
Status: **Draft.**

## Problem

Calls show on the timeline mixed with every other change, so staff cannot quickly see who called a customer, when, and what came of it. Suppliers and contacts have no call history at all unless they are made CRM leads.

## Goal

- **Customer**, **Supplier**, **Lead** and **Contact** have a **Calls** tab in Desk.
- The tab lists every call linked to the record, newest first: direction, duration or **Missed**, the staff member, the date and time, and the outcome.
- Each row has a call back button. A row with a recording has **Listen**, which opens an audio player in the row, the way CRM's call activity does (spec 009 fills it).

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Which doctypes | Everyone we call: Customer, Supplier, Lead, Contact (decided 2026-11-28). The fixture holds a list, so adding a doctype later is one row |
| 2 | How the tab is added | Custom fields `custom_calls_tab` (Tab Break, label **Calls**) and `custom_calls_html` (HTML), because a v15 form has no API to add a tab from JS. They are created by `create_custom_fields` in `after_migrate` only when ERPNext is installed, not as fixtures, because a fixture on Customer would fail on a CRM-only site |
| 3 | What a Customer shows | Calls linked to the Customer, plus calls linked to its Contacts. Same for Supplier. A Lead shows its own and its Contact's |
| 3a | Who sees them | Everyone who can open the record sees all its calls, notes and outcomes (decided 2026-11-28). Recordings stay limited to the users on the call and **FreePBX Manager** (spec 009) |
| 4 | Data | One method, `freepbx.api.call_log.get_calls(doctype, name, limit=20, start=0)`. It checks `frappe.has_permission(doctype, "read", name)` first. It reads **Call Log** through the `Dynamic Link` table in one query, not one per row |
| 5 | Drawing | A form script in `freepbx/public/js/desk/calls_tab.js` draws the list into `custom_calls_html` on `refresh`, with **Load more** for the next 20 |
| 6 | Look | The mockup's rows: an arrow icon (green incoming, brand outgoing, red missed), **Incoming · 4 min 12 s**, the queue or outcome under it, the staff name and time, and the outcome on the right |
| 7 | URL | The tab keeps its place on refresh using Frappe's own tab in the URL hash |

## Data

Adds the two custom fields on four doctypes. Reads **Call Log**, **Dynamic Link**, **Telephony Call Type**. Needs ERPNext: without it, the tab is not added.

## Phases

### Phase 0: check the site

- Confirm Frappe v15 keeps the active tab on refresh for a custom Tab Break, and how the hash looks.
- Count Call Logs on `evergro.local` and check the query plan of `get_calls` on the `Dynamic Link` index (`link_doctype`, `link_name`).

### Phase 1: the tab on Customer

- Build: the custom fields for **Customer** only, `get_calls`, the form script.
- Check automatically: a backend test that `get_calls("Customer", ...)` returns the customer's call and its contact's call, and raises `PermissionError` for a user without read on that customer.
- Check by hand: make a call from a test customer (spec 002), open **Customer** > **Calls**, see the row, refresh the page and stay on **Calls**.

### Phase 2: Supplier, Lead and Contact, and call back

- Build: the custom fields on the other three, the call back button using `freepbx.softphone.call(number)`.
- Check automatically: Playwright opens a Supplier, the **Calls** tab lists a seeded call, **Call back** opens the softphone card.
- Check by hand: the same on a Lead and a Contact.

## Tests

- Unit: `get_calls` filters, ownership and paging.
- Playwright: Supplier **Calls** tab and call back.

## Out of scope

- Recording playback (spec 009). WhatsApp tab (`frappe_whatsapp`). CRM pages: CRM has its own call list.

## Open questions

None. Answered on 2026-11-28: No **Calls** tab on Sales Order or Project. Their calls are reached through the Customer.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Updated with your answers (Calls tab doctypes, Away follows DND both ways, recordings as private files, playable by users on the call and FreePBX Manager).
- 2026-11-28: Review fixes: checked Call Log, CRM Call Log and ERPNext facts on evergro.local and corrected the spec to match (see data-model.md).
- 2026-11-28: Everyone who can open the record sees its calls.
- 2026-11-28: Open question answered: No **Calls** tab on Sales Order or Project. Their calls are reached through the Customer.
