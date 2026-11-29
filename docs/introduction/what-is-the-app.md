---
title: What is the FreePBX app
---
The FreePBX app turns the browser into a phone on our FreePBX system, so staff can call and answer anyone from the Frappe screen they already have open. It matters because today staff can only call people who are leads in Frappe CRM.

## Who uses it

| Who | What they do |
| :--- | :--- |
| Staff with an extension | Make and take calls in the browser, write notes, and see the call history of a customer, supplier, lead or contact |
| Admin | Sets up the connection to FreePBX and gives each user an extension |

## What works today

- Answering calls in Frappe CRM at `/crm` with the same phone card as Desk, served by this app on upstream CRM with no change to CRM's files (spec 008 phase 1). CRM's own **Call** buttons are wired to it in phase 2.
- Each call is saved as a **CRM Call Log** and linked to the matching Contact, CRM Lead or CRM Deal.
- `evergro.local` still runs our fork of Frappe CRM (`evergro/crm`, branch `freepbx`) until spec 011. Its own phone stands down when ours is on the page.

## What is planned

| Planned | Spec |
| :--- | :--- |
| Install without CRM, and a **FreePBX Telephony Agent** record per user | [001](../../specs/001-standalone-app-and-freepbx-telephony.md) |
| A softphone in ERPNext Desk with click to call on phone numbers | [002](../../specs/002-desk-softphone.md) |
| A **Calls** tab on Customer, Supplier, Lead and Contact | [003](../../specs/003-calls-tab.md) |
| Hold, keypad, outcome after the call, add task | [004](../../specs/004-call-controls-and-wrap-up.md) |
| Blind and attended transfer | [005](../../specs/005-transfer.md) |
| A phone icon in the navbar with **Available** and **Away** | [006](../../specs/006-phone-panel-and-availability.md) |
| The same call history in ERPNext and CRM | [007](../../specs/007-call-log-mirror.md) |
| The softphone in upstream CRM with no fork | [008](../../specs/008-crm-softphone-without-fork.md) |
| Desk phone calls and recordings pulled from FreePBX | [009](../../specs/009-cdr-sync-and-recordings.md) |
| Unknown numbers classified as Lead, Customer or Supplier | [010](../../specs/010-classify-unknown-numbers.md) |

## Related pages

- [How a call works](how-it-works.md)
- [Set up an extension](../guides/set-up-an-extension.md)
