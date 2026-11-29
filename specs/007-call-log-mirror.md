# Call Log mirror

Date: 2026-11-28
Status: **Done** (2026-11-29).

## Problem

ERPNext keeps calls in **Call Log** and CRM keeps them in **CRM Call Log**. A call made from Desk would be invisible in CRM, and a call logged in CRM (by our softphone today, or by hand) would be invisible on the Customer in Desk.

## Goal

- On a site with ERPNext and CRM, every call is in both doctypes with the same `id`, and an edit on one side shows on the other.
- On a site with only one of them, nothing is mirrored and nothing breaks.
- Calls already in **CRM Call Log** on `evergro.local` are copied into **Call Log** once.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Which is the record | **Call Log** when ERPNext is installed. **CRM Call Log** is a mirror. The mirror runs both ways, so a call created in CRM is copied too (decided 2026-11-28) |
| 2 | Key | The standard `id` field, which names both doctypes. No custom field |
| 3 | Trigger | An `on_update` doc event (it also runs on insert, Phase 0) on both doctypes call `freepbx.services.mirror.copy_to_crm` or `copy_to_erpnext`. Same request and transaction, so a failed copy fails the save loudly instead of drifting |
| 4 | Loops | The copy sets `frappe.flags.freepbx_mirroring`. The doc events return early when it is set |
| 5 | Fields | `id`, `type`, `duration`, `start_time`, `end_time`, `recording_url`, `medium` map one to one. `employee_user_id` ↔ `caller` (outgoing) or `receiver` (incoming). `telephony_medium` is set to **FreePBX** for our calls and copied as is for others |
| 5a | Status | One to one, except **Queued** on Call Log ↔ **Initiated** on CRM Call Log, because Call Log has no `Initiated` |
| 5b | Numbers | `from` and `to` are Phone fields on **CRM Call Log**, so a withheld number or a short code is cleaned the way today's `_clean_number` does before it is copied. **Call Log** keeps the number as FreePBX gave it |
| 5c | Notes | `summary` on Call Log ↔ an **FCRM Note** linked from the CRM Call Log's `note`, the way CRM's `add_note_to_call_log` makes one, so notes show in CRM's call activity and the lead's Notes tab (decided 2026-11-28) |
| 6 | People | The person is found again on the other side by number (`find_parties`), not by name, because CRM Lead and ERPNext Lead are different records. **Contact** is shared by both apps, so a Contact link is copied directly. CRM side: `reference_doctype` is the CRM Lead or CRM Deal with that number |
| 7 | Deletes | Deleting one side does not delete the other. A **FreePBX Manager** deletes both by hand. Reason: deleting customer data is never automatic (global rules) |
| 8 | Backfill | Patch `copy_crm_call_logs_to_call_log` copies each **CRM Call Log** that has no **Call Log** with its `id`. It creates records and changes nothing, so it is safe to run twice |

## Data

Reads and writes **Call Log** and **CRM Call Log**. No new fields.

## Phases

### Phase 0: check the site

- `links` on **CRM Call Log** is a Table of **Dynamic Link** (checked 2026-11-28). Confirm what CRM puts in it.
- Count **CRM Call Log** records on `evergro.local` by `telephony_medium`, and check no `id` clashes with a **Call Log** `id`.
- Confirm CRM's Call Log list and the Lead activity read `reference_doctype` and `reference_docname`, so a mirrored call shows on the CRM Lead.

Results on 2026-11-29 (`evergro.local`):

| Check | Found |
| :--- | :--- |
| **CRM Call Log** records | 68: 62 **FreePBX**, 6 **Manual**. Status: 44 Completed, 15 Canceled, 6 Failed, 2 No Answer, 1 In Progress. None has a `note` |
| **Call Log** records | 36. No `id` is in both doctypes, so the backfill clashes with nothing |
| `reference_doctype` | **CRM Lead** on all 68 |
| `links` | **CRM Lead** (57), **CRM Task** (1), **FCRM Note** (1). CRM's own `add_note_to_call_log` puts its note in `links`, not in `note`; our softphone puts it in `note`. CRM's `get_call_log` reads both |
| CRM activity | `crm.api.activities.get_linked_calls` reads calls by `reference_docname` and by a `links` row, so a mirrored call with `reference_docname` set shows on the CRM Lead |
| Deal's Customer | CRM's `get_local_customer(deal)` in **ERPNext CRM Settings**: the **Customer** whose `crm_deal` is the deal, else the deal's `erpnext_customer`. The mirror calls it rather than reading the fields itself |
| Doc events | Neither ERPNext nor CRM hooks **CRM Call Log** or **FCRM Note**. ERPNext's **Call Log** dedupes its `links` in `validate` and links a Contact and a Lead by exact number in `before_insert` |
| `on_update` on insert | Frappe v15 runs `on_update` after `after_insert` on every insert, so one `on_update` hook covers both (decision 3) |

### Phase 1: ERPNext to CRM

- Build: `copy_to_crm` and its doc events, the field and people mapping.
- Check automatically: a backend test inserts a **Call Log** and asserts a **CRM Call Log** with the same `id`, status and note. Updating the status updates the mirror. A test with CRM missing (patched `is_crm_installed`) asserts nothing is written.
- Check by hand: call a CRM lead's number from Desk. The call shows on the lead in `/crm`.

### Phase 2: CRM to ERPNext

- Build: `copy_to_erpnext`, the loop guard.
- Check automatically: a backend test inserts a **CRM Call Log** and asserts the **Call Log**, then updates the **Call Log** and asserts exactly one save on each side (no loop).
- Check by hand: log a manual call in CRM. It shows in the Customer's **Calls** tab in Desk.

### Phase 3: backfill

- Build: the patch from decision 8.
- Check automatically: run the patch twice on fixtures and assert one **Call Log** per **CRM Call Log**.
- Check by hand: on `evergro.local`, run `bench migrate`, then compare the counts of both doctypes.

## Tests

- Unit: mapping, loop guard, missing app, backfill run twice.
- Playwright: none. The UI is covered by 003 and 008.

## Out of scope

- Mirroring to any other app. Merging duplicate people.

## Open questions

None. Answered on 2026-11-28: A call linked to a CRM Deal also links the Customer that CRM's ERPNext sync set on the deal. Phase 0 finds the field that holds it.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Review fixes: checked Call Log, CRM Call Log and ERPNext facts on evergro.local and corrected the spec to match (see data-model.md).
- 2026-11-28: Notes mirror as an FCRM Note.
- 2026-11-28: Open question answered: A call linked to a CRM Deal also links the Customer that CRM's ERPNext sync set on the deal. Phase 0 finds the field that holds it.
- 2026-11-29: Phase 0 done on evergro.local, results under Phase 0. Decision 3 now uses `on_update` only, because Frappe v15 runs it on insert too, so `after_insert` would copy twice.
- 2026-11-29: Phase 1 done. `freepbx/services/mirror.py` with `copy_to_crm`, hooked on **Call Log** `on_update`. The CRM Lead or Deal lookup moved from `freepbx/api/call_log.py` into `mirror.get_crm_reference`, shared with the fork's `create_call_log`. 7 backend tests (same id, Queued to Initiated, owner field by direction, update, note, withheld number, Manual medium, CRM missing); full suite 73 passing. Differs from plan: the mirror sets only `reference_doctype` and `reference_docname`, never a `links` row for the lead, because CRM's `get_linked_calls` reads both and would list the call twice. `telephony_medium` is **FreePBX** when the Call Log's `medium` is an extension on a **FreePBX Telephony Agent**, else CRM's own default **Manual**. Contact links are copied on every save; the lead or deal is found only when the mirror is created. The **FCRM Note** now also points at the call's lead or deal, so it shows on that record's Notes tab (also for notes saved on a CRM-only site). Hand check without dialing: `start_call` as extension 305 to CRM lead `CRM-LEAD-2026-00013`'s number, then `update_call` to Completed and `save_wrap_up`; CRM's `get_activities` listed the call once on the lead and the note on its Notes tab. Rolled back after. Not done by hand: a real call dialed from Desk (the lead numbers are real people).
- 2026-11-29: Phase 2 done. `copy_to_erpnext` on **CRM Call Log** `on_update`, the loop guard as a `mirroring()` context manager around every copy save. 7 more backend tests (same id, Initiated to Queued, owner by direction, one save on each side, note both ways, deal's Customer, ERPNext missing); full suite 80 passing. With both guards removed the one-save test fails with `RecursionError`. Differs from plan: an `on_update` on **FCRM Note** copies a call note edited in CRM to the Call Log's `summary`, because CRM edits the note without saving the call, so decision 5c would only work one way. The note is found by `note` or by an **FCRM Note** row in `links`, which is where CRM's own `add_note_to_call_log` puts it. Notes are compared as plain text, so a CRM note's formatting is kept until the Desk summary really changes. The deal's Customer comes from CRM's `get_local_customer` only while **ERPNext CRM Settings** is enabled on this site, because the fields that hold it exist only then; it is off on evergro.local, so that test mocks the lookup. Hand check: a manual **CRM Call Log** inserted through `frappe.client.insert` as the dev user to Customer `GM2423HF`'s number showed on that Customer's **Calls** tab (`get_calls`). Rolled back after.
- 2026-11-29: Phase 3 done. Patch `freepbx.patches.v0_3.copy_crm_call_logs_to_call_log` runs `copy_to_erpnext` for each **CRM Call Log** with no **Call Log** of that id, and changes nothing else. A new Call Log takes the CRM call's `creation` and `owner`, which Frappe keeps only inside a patch, so ERPNext's list (sorted by `creation`) does not show old calls as new. 2 backend tests (run twice gives one Call Log each with the old date kept; an existing Call Log keeps its summary and `modified`, and that test fails when the patch copies every call); full suite 82 passing. Hand check: `bench --site evergro.local migrate` ran the patch. Before: 68 **CRM Call Log**, 36 **Call Log**. After: 68 and 104, no CRM call without its Call Log, all 68 with the CRM `creation`, statuses the same (44 Completed, 15 Canceled, 6 Failed, 2 No Answer, 1 In Progress), 22 linked to a person (the rest are calls between extensions). Not in the plan: the 36 Call Logs made before the mirror have no **CRM Call Log**. Each gets one the next time it is saved. Decision 8 copies only CRM to ERPNext.
