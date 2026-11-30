# Classify unknown numbers

Date: 2026-11-28
Status: **Done.** Phases 0 to 3 built and checked.

## Problem

Calls from new people match nobody, so they sit in the call history with only a number. Nobody is asked to turn the caller into a Lead, Customer or Supplier, and staff forget who called.

## Goal

- When a call's number matches nobody, the user on the call gets a task: **Classify this number**.
- They pick **Lead**, **Customer**, **Supplier** or **Disregard**. Picking one creates the record, or links an existing one, and every call from that number links to it.
- A disregarded number (a wrong number, a sales call to us) is never asked about again.
- Calls on an extension with no Frappe user go to the fallback user, Administrator by default.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | One per number | **FreePBX Call Classification**, unique on the match key, so ten calls from one number ask once |
| 2 | Who is asked | The user on the first call. On an extension with no user: `fallback_user` in **FreePBX Settings** |
| 3 | How they are asked | A standard **ToDo** assigned to that user, referencing the classification, so it shows in their Desk notifications and ToDo list |
| 4 | When | At the end of a browser call (the after-call screen shows **Classify this number** right away) and from the CDR sync (spec 009) |
| 5 | Lead | Creates an ERPNext **Lead** with the number as `mobile_no` and the user as `lead_owner`. On a CRM-only site, a **CRM Lead**, and **Customer** and **Supplier** are not offered because those doctypes do not exist there |
| 6 | Customer or Supplier | Pick an existing one (adds the number to its primary Contact) or create one with a new Contact holding the number |
| 7 | Relinking | Classifying relinks every **Call Log** whose number has that match key, and the mirror (007) updates **CRM Call Log**. Only links are added. Nothing is deleted |
| 7a | No real number | A withheld caller is never classified, and feature-code calls are not logged (spec 009 decision 8e) |
| 8 | Disregard | Sets the status to **Disregarded** and closes the ToDo. Calls stay logged to the user with no person |

## Data

Adds **FreePBX Call Classification** and `fallback_user` on **FreePBX Settings** (`data-model.md`). Creates **Lead**, **Customer**, **Supplier**, **Contact** and **ToDo** only when a user picks them.

## Phases

### Phase 0: check the site

- Confirm Lead creation needs no mandatory fields we do not have (company, territory) on `evergro.local`.

### Phase 1: ask and disregard

- Build: the doctype, creation from a browser call with no match, the ToDo, **Disregard**.
- Check automatically: backend tests: two calls from one unknown number make one classification and one ToDo. A disregarded number makes no new ToDo on the next call.
- Check by hand: call a number that is on no record, hang up, see **Classify this number**, choose **Disregard**.

### Phase 2: make a Lead, Customer or Supplier

- Build: the **Classify this number** dialog with the four choices, decisions 5 to 7.
- Check automatically: tests that classifying as Supplier creates the Supplier and Contact and relinks both earlier calls.
- Check by hand: classify a test number as **Lead**. The Lead's **Calls** tab lists both calls.

### Phase 3: outside calls and the fallback user

- Build: classification from the CDR sync, and the fallback user for extensions with no Frappe user.
- Check automatically: a test with a CDR row on an extension with no **FreePBX Telephony Agent**: the call is logged and Administrator gets the ToDo.
- Check by hand: call a new number from a desk phone that is not in Frappe, and see the task for Administrator after the next sync.

## Tests

- Unit: one per number, disregard memory, relink, fallback user.
- Playwright: classify as Lead from the after-call screen.

## Out of scope

- Merging two existing records that share a number. Automatic classification.

## Open questions

None. Answered on 2026-11-28: A Customer created here gets no portal login. That stays a separate step in the portal app.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Review fixes: checked Call Log, CRM Call Log and ERPNext facts on evergro.local and corrected the spec to match (see data-model.md).
- 2026-11-28: Open question answered: A Customer created here gets no portal login. That stays a separate step in the portal app.
- 2026-11-29: Phase 0 on `evergro.local`: **Lead** inserts with only a first name and `mobile_no`, with no company or territory. **Customer** and **Supplier** need only a name (type defaults to Company, Customer group and territory default in **Selling Settings**, **Supplier Group** is not required). **Contact** has no required field. CRM is installed too, so **CRM Lead** exists, but decision 5 makes an ERPNext **Lead** when ERPNext is installed.
- 2026-11-29: Phase 1 built: doctype **FreePBX Call Classification** (named by the match key, readable only by the user asked and managers), `freepbx/services/classification.py`, `freepbx/api/classification.py` (`disregard_number`), `update_call` returning `classification` once a call has a final status, **Classify this number** with **Disregard** on the after-call screen, and **Disregard** on the classification form that the **ToDo** opens. Differences from the plan: the question is made when the call reaches a final status, so a missed call is asked about too (the after-call screen shows only after an answered call, the **ToDo** always). A call that did not match is linked to the classification in its `links` until it is classified. Checks: 7 backend tests (two calls ask once and both link, a missed call asks, disregarded never asks again and the next call is not linked, a known number and a withheld or short number never ask, only the user asked can disregard, each user sees only their own) and 3 Vitest tests. Hand check on `evergro.local` without dialling a stranger: a throwaway agent ended a call to a made-up number through the same API the phone uses, the card showed **Classify this number**, and clicking **Disregard** set **Disregarded**, closed the **ToDo** and showed the message.
- 2026-11-30: Phase 0 correction: a new **Customer** fails here, because **Selling Settings** › **Default Customer Group** is **All Customer Groups**, a group. The app passes that setting explicitly and, when it is a group, fails with a message naming it. It does not hard-code a group or change the setting, which the portal shares. Set it to **Individual** (or another non-group) before classifying numbers as Customers.
- 2026-11-30: Phase 2 built: `freepbx/services/classify_records.py`, `classify_number` and `find_records` in `freepbx/api/classification.py`, the choices on the after-call screen (with **Add to …** for an existing Customer or Supplier as you type), and **Classify** › **Lead**, **Customer**, **Supplier** on the classification form the **ToDo** opens. Differences from the plan: records are made with the user's own permissions (no `ignore_permissions`), so a Supplier needs **Purchase Master Manager** and a Lead or Customer **Sales User**. A new Customer or Supplier is saved with `mobile_no`, and ERPNext makes its primary Contact with the number itself. Found while testing: ERPNext's `link_existing_conversations` (after a **Contact** insert) links calls with the new number to the Contact and then calls `frappe.db.commit()`. Its linking overlaps decision 7 harmlessly, because ours adds a link only when missing. The commit made the Phase 2 tests leave records on `evergro.local`, so those tests now block `commit`. The leaked test records were deleted, and only this app's (the portal's test records were left alone). In real use it commits partway through classifying, and the steps after it are plain saves. Checks: 9 more backend tests (choices offered, Supplier with Contact relinks both calls, Lead owned by the user, existing Customer gets the number on its Contact, Customer group must not be a group, a classified number is not asked again, only the user asked can classify, a user without rights can't make a Supplier, a name is required), 2 more Vitest tests, and two test runs that left nothing behind. Hand check on `evergro.local`: two calls from `0715550167` and `+27 71 555 0167` asked once, **Lead** › name › **Make Lead** on the card made Lead `Zodwa Khumalo (test)`, and its **Calls** tab lists both calls. The same through the form: **Classify** › **Lead** made `Bongani Dube (test)`, set **Classified** and closed the **ToDo**.
- 2026-11-30: Phase 3 built: the CDR sync asks `ask_to_classify` after it inserts a new call, so a desk phone call from an unknown number asks the extension's user, or `fallback_user` on an extension with no agent. Merged browser calls were already asked when they ended, and asking again is harmless. Note for production: the first sync there reads the whole CDR, including the CSV backfill (spec 009 decision 10), so every unknown number from 16 Oct onwards is asked about once, mostly to the users of 305 and 301 (301 has no agent, so Administrator). Checks: 4 backend tests (an extension with no agent asks the fallback user, a desk phone call asks the extension's user, a second read asks once, a withheld caller is logged but not asked), which fail with the call removed. Hand check against the live PBX data instead of dialling a stranger: one real CDR call on 301 to a number on no record was deleted and synced again, and Administrator got exactly one **ToDo** while the other 89 calls were only updated. That classification is left on `evergro.local` as a real one. Playwright `tests/e2e/classify.spec.js` classifies as Lead from the after-call screen without a real call and passed; its clean-up runs as Administrator through `bench execute` (`delete_classification`). Hand-check records were deleted.
- 2026-11-30: Fix (order item 17b): `find_parties` also searches **CRM Lead** and **CRM Deal** `mobile_no` and `phone` (same digit comparison and match key) when CRM is installed, so a call from or to a CRM lead or deal links to it and is no longer asked about as unknown. Without CRM nothing changes. They sort after ERPNext Lead and before Contact. Differs from plan: none. Note that CRM clears a deal's `phone` and `mobile_no` unless its primary contact has one, so a deal matches through what CRM keeps there.
