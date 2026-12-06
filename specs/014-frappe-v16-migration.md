# Frappe v16 migration (freepbx)

Date: 2026-12-06
Status: **Draft.** The master spec is `portal/specs/056-frappe-v16-migration.md`. Read it first: it holds the decisions, the phases, the test plan and the open questions. This file lists only what is specific to this app.

## Problem

The app runs inside Desk and inside Frappe CRM through `doctype_js` and a CRM loader. v16 changes how Desk and its JS load, how `has_permission` hooks answer, and the default sort of list calls. The CRM fork is not carried over, so upstream CRM must be on a v16 release first.

## Goal

The softphone, the Calls tab, the call log, the CDR sync and the classify flow work on Frappe v16, in Desk and in CRM, with the same call history. Until the cutover the app still runs on v15.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Pins | Already `>=15.0.0,<17.0.0`. Phase 1 changes nothing there; the cutover raises the floor |
| 2 | Order | Spec 011 (retire the CRM fork) finishes before Phase 2, so dev and production run the same CRM |
| 3 | Permissions | The 2 `has_permission` hooks return `True` or `False`. Call recordings stay limited by role, and a test proves it |

## Doctypes

None new. Touched: the `Calls` Workspace, three reports, `doctype_js` for Customer, Supplier, Lead and Contact, the navbar icon.

## Data

None new. The call log and the CDR rows are restored from the backup, not rebuilt. Patches stay safe to run twice.

## Phases

### Phase 1: v16 safe code on v15

- Build: 69 `FrappeTestCase` uses; explicit `order_by` on the 43 list and 69 value calls that depend on order, above all "latest call for this person" and the CDR sync cursor; the 2 `has_permission` hooks; review the 8 `frappe.db.commit()` calls; the 3 raw SQL calls.
- Check automatically: the full suite on `test-freepbx.local`, plus a test per changed order dependency and per permission hook.
- Check by hand: on `evergro.local` the Calls tab of a customer shows the same calls in the same order.

### Phases 3 to 7

- Build: the softphone card and navbar icon on v16 Desk; `/crm` loading with upstream CRM on v16; the CDR sync job, recordings and the classify flow.
- Check automatically: the Playwright suite in `tests/` against `evergro-v16.local`.
- Check by hand: one real outside call from a desk phone shows on the customer's Calls tab (also the open check from spec 009), and one browser call both ways.

## Tests

As the master spec.

## Out of scope

The PBX itself, the AI receptionist (spec 013) and the dashboard (spec 012).

## Open questions

See the master spec. Also: does the upstream CRM release for v16 keep the hooks our loader uses? Phase 0 checks.

## Progress

- 2026-12-06: Spec written.
