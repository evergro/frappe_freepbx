# Retire the CRM fork

Date: 2026-11-28
Status: **In progress.** `evergro.local` runs upstream CRM since 2026-11-30. Playwright and the hand checks wait for a test login (see Progress).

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

#### Phase 0 findings (2026-11-30)

Diff of the fork branch `freepbx` (`c407d394`) against its base (`5e1df8ca`, 1.89.1): 15 files. Checked on `evergro.local`:

| Fork change | Still needed on dev? |
| :--- | :--- |
| `FreePBXCallUI.vue`, `freepbxTones.js`, `CallUI.vue` edits | No. Replaced by specs 002 to 008. Not ported (parity gaps below) |
| `FreePBXSettings.vue`, `TelephonyPage.vue`, `TelephonySettings.vue`, `AppSidebar.vue` | No. Settings are in Desk (decision 7 of spec 008) |
| `crm_telephony_agent.json`: `freepbx_extension`, `freepbx_password`, `default_medium` option | The one agent (`ntandomazibuko2@gmail.com`, 305) is already in **FreePBX Telephony Agent**, along with 9399. Its `default_medium` was still `FreePBX`, which upstream's Select rejects on save, so it was cleared by hand. The old columns stay in the table, unread |
| `crm_call_log.json`: `FreePBX` option on `telephony_medium` | 118 **CRM Call Log** rows hold `FreePBX`. Our Property Setter (`install.py`) keeps the option, as on production. Nothing to do |
| `crm/integrations/api.py`: `freepbx` flag | Done by `freepbx.overrides.is_call_integration_enabled` (spec 001) |
| `CallLogs.vue` text | Cosmetic |
| Old API paths `freepbx.api.*` | Called only by the fork. Removed in Phase 2 |

Nothing else on the bench, in the other apps (`portal`, `frappe_paystack`, `erpnext`) or in the site data references the fork. Parity gaps from spec 008 that remain and are not dependencies: the card does not show the contact's photo, and the name does not link to the CRM Lead or Deal. Production already runs without them. Dev now runs the production CRM version, 1.92.0.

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

- Upstream PR to CRM (a separate task after this spec, decided in spec 008).

## Open questions

None. Phase 0 checks the fork's diff file by file for anything else on `evergro.local` that depends on it, and records it here.

## Progress

- 2026-11-28: Spec written.
- 2026-11-30: Phase 0 done (findings above). Owner allowed the switch on `evergro.local` (parity gaps accepted, fork kept).
- 2026-11-30: Phase 1 switch done. Backup `sites/evergro.local/private/backups/20261130_184144-*` (with files). `apps/crm` was on the fork `freepbx` at `c407d394`; it is now on local branch `upstream-main` tracking remote `frappe` (`https://github.com/frappe/crm.git`) at `638bf3db2` (1.92.0, the production version). The old `origin`/`upstream` remotes both point at `evergro/crm` and were left alone. Done under `flock .claude/bench.lock`: `yarn install`, `pip install -e`, `bench build --app crm` and `--app freepbx`, `migrate`, clear cache. `bench start` was not touched. To switch back: `cd apps/crm && git checkout freepbx`, then the same install, build and migrate under the lock. Backend suite 148 OK (3 skipped) before and after the switch.
- 2026-11-30: Phase 2 done on branch `feat/011-retire-crm-fork`. Removed `create_call_log`, `update_call_log` and the `freepbx.api` wrappers (`get_sip_config` stays at `freepbx.api.softphone`), and the `window.__freepbxActive` flag the fork's phone read. The tests that used `create_call_log` to make a CRM Call Log use `make_crm_call_log` instead. New test `test_the_old_fork_paths_are_gone`. Rewrote `README.md` (783 lines about the fork down to the install, configure and PBX requirements) and `docs/development/run-locally.md`; updated `AGENTS.md`, `ARCHITECTURE.md`, `docs/reference/api.md`, `docs/reference/doctypes.md`, `docs/introduction/*` and `specs/data-model.md`. Checked: backend 147 OK (3 skipped), Vitest 78, ruff. The README's install steps are the same commands run on dev, but were not followed on a fresh site.
- Not done: the Playwright suite (specs 002 to 008) and the hand checks. All 19 tests skip because they need a login with an extension. `~/.config/evergro/e2e.env` has staff and customer logins but no `FREEPBX_E2E_*` variables, and its staff user has no extension. The only users with an extension are `ntandomazibuko2@gmail.com` (305) and `lerato.demo@example.com` (9399), whose passwords are not known. Setting a temporary password for the owner's user was refused by the permission system, so it was not done. An extension cannot be shared (`Extension 305 is already assigned`). The incoming-call tests also need `FREEPBX_E2E_CALLER_EXTENSION` (a second extension).
- Handoff: branch `feat/011-retire-crm-fork`, Phases 0 to 2 committed. Left: run `yarn e2e` with `FREEPBX_E2E_USER`, `FREEPBX_E2E_PASSWORD`, `FREEPBX_E2E_WSS=wss://pbx.landscapers.evergro.co.za:8089/ws`, `FREEPBX_E2E_CRM_NUMBER='*43'` once the owner supplies a login, do the three hand checks (call from a CRM lead, answer in `/crm`, both calls in Desk), then squash merge into local `main`.
