# Retire the CRM fork

Date: 2026-11-28
Status: **Draft.** Ask before switching `apps/crm` on any site.

## Problem

`evergro.local` still runs `evergro/crm` branch `freepbx`. Until it runs upstream Frappe CRM, we keep paying for the fork on every upgrade.

## Goal

- `apps/crm` on `evergro.local` runs upstream `frappe/crm` with no local changes.
- Everything staff did with the fork still works, now through this app.
- The README explains the new install, with no fork step.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | When | Only after the parity list from Phase 0 of spec 008 is all done and its Playwright tests pass on a test site with upstream CRM |
| 2 | CRM version | The upstream version the fork was based on (1.89.1) or newer, whichever the 008 Playwright tests pass on |
| 3 | The fork | The `evergro/crm` branch `freepbx` is kept, not deleted, until you say so |
| 4 | Old API paths | The wrappers kept in spec 001 (`freepbx.api.get_sip_config`, `create_call_log`, `update_call_log`) are removed in this spec |

## Data

None changed. **CRM Call Log** records made by the fork stay, and are already in **Call Log** through the backfill in spec 007.

## Phases

### Phase 0: check

- Tick every row of the parity list from spec 008. Record the CRM version to move to.

### Phase 1: switch

- Build: nothing in this repo. On `evergro.local`, with your go-ahead, switch `apps/crm` to upstream, then `bench build --app crm`, `bench --site evergro.local migrate`.
- Check automatically: the full Playwright suite of specs 002 to 008, and `bench run-tests --app freepbx`.
- Check by hand: call from a CRM lead, answer an incoming call in `/crm`, and see both calls in Desk.

### Phase 2: clean up

- Build: remove the old API wrappers, rewrite `README.md` and `docs/development/run-locally.md` without the fork.
- Check automatically: a test that the old paths no longer exist.
- Check by hand: follow the README on a fresh site and make a call.

## Tests

- Playwright: the whole suite on upstream CRM.

## Out of scope

- Upstream PR to CRM (open question 1 of spec 008).

## Open questions

1. Does anything else on `evergro.local` depend on the fork's other changes (for example the **CRM Telephony Agent** layout)? Default: no. Phase 0 checks the fork's diff file by file.

## Progress

- 2026-11-28: Spec written.
