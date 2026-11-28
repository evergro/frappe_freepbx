# Standalone app and FreePBX Telephony Agent

Date: 2026-11-28
Status: **Done** (2026-11-28), apart from two hand checks listed in Progress. Every other spec depends on this one.

## Problem

The app has `required_apps = ["crm"]`, keeps each user's extension in custom fields on **CRM Telephony Agent** and imports `crm` at module level. A site with ERPNext only cannot have it without CRM, because Frappe installs every required app first, so staff cannot call customers or suppliers without first making them CRM leads.

## Goal

- `bench install-app freepbx` works on a site with Frappe only, ERPNext only, CRM only, or both.
- An admin gives a user an extension on a **FreePBX Telephony Agent** record in Desk.
- The existing extension 305 keeps working on `evergro.local`, moved over by a patch.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Required apps | `["frappe"]`. ERPNext and CRM are detected with `"erpnext" in frappe.get_installed_apps()`, wrapped once in `freepbx.services.apps` (`is_erpnext_installed`, `is_crm_installed`) |
| 2 | Agent record | New doctype **FreePBX Telephony Agent**, named by `user`, shaped like `frappe/telephony`'s **TP Telephony Agent** (`user`, `user_name`, `call_receiving_device`), plus `extension`, `extension_password`, `enabled`, `availability` |
| 3 | Validation | Moves from `events.validate_agent` on **CRM Telephony Agent** into the **FreePBX Telephony Agent** controller: digits only, 2 to 8 long, unique |
| 4 | Data move | Patch `freepbx.patches.v0_2.move_agents_to_freepbx_telephony_agent` copies `freepbx_extension` and `freepbx_password` (with `get_password`) into **FreePBX Telephony Agent**. Skips users that already have one, so it is safe to run twice |
| 5 | Old custom fields | Deleted by a second patch only after the first has copied them. The CRM select options (`FreePBX` on `telephony_medium`) stay until spec 008 |
| 6 | Roles | Fixtures `FreePBX Agent` and `FreePBX Manager`. Saving an enabled **FreePBX Telephony Agent** adds `FreePBX Agent` to the user |
| 7 | API split | `freepbx/api.py` becomes `freepbx/api/softphone.py` (`get_sip_config`) and `freepbx/api/call_log.py`. The old dotted paths stay as thin wrappers until spec 011 removes the fork that calls them |
| 8 | Optional apps stay optional | Installing `freepbx` on an ERPNext-only site does not install CRM, and on a CRM-only site does not install ERPNext. Nothing in `hooks.py`, fixtures or `after_migrate` names a CRM or ERPNext doctype unless the app is installed |

## Data

Adds **FreePBX Telephony Agent**, roles `FreePBX Agent` and `FreePBX Manager`. Reads **CRM Telephony Agent** once in the patch. See `data-model.md`.

Admins manage agents from the standard List view (`/app/freepbx-telephony-agent`) and Report view (`/app/freepbx-telephony-agent/view/report`). Frappe gives both to every non-single doctype, so no code is needed. The List view shows the user name (title), enabled (as status), and `extension` and `availability` (`in_list_view`). The Report view shows every field. Filters are `extension`, `enabled` and `availability`.

## Phases

### Phase 0: check the site

- List **CRM Telephony Agent** records with a `freepbx_extension` on `evergro.local`, and the extension numbers in use on the PBX.
- Confirm `bench --site <new site> install-app freepbx` fails today on a site without CRM, and record the error.

Results on 2026-11-28:

| Check | Found |
| :--- | :--- |
| **CRM Telephony Agent** with `freepbx_extension` | One: user `ntandomazibuko2@gmail.com`, extension `305`, password stored, `default_medium` `FreePBX`, `call_receiving_device` `Computer` |
| Custom fields | `freepbx_section`, `freepbx_extension`, `freepbx_password` on **CRM Telephony Agent** |
| Property setters | `options` on **CRM Telephony Agent** `default_medium` and **CRM Call Log** `telephony_medium` (both add `FreePBX`) |
| **FreePBX Settings** | Enabled, `pbx.landscapers.evergro.co.za`, `wss://pbx.landscapers.evergro.co.za:8089/ws`, `27` / `0` / `00` |
| Roles `FreePBX Agent`, `FreePBX Manager` | Do not exist yet |
| **Telephony Call Type** records | None |
| Frappe | `v15.124.0` |
| Install without CRM | Does not fail. `frappe/installer.py` `install_app` (line 287) installs every app in `required_apps` first, so `install-app freepbx` on an ERPNext-only site silently installs CRM too. That is the real problem: a site cannot have this app without CRM. Not yet run on a fresh site (needs the MariaDB root password) |
| `crm` imports | Already inside functions only (`api._link_reference`, `overrides.is_call_integration_enabled`). The hard ties are `required_apps` and the `doc_events` hook on **CRM Telephony Agent** |
| Extensions in use on the PBX | Not checked. Needs read access to the PBX (FreePBX admin or `asterisk -rx "pjsip show endpoints"`) |

### Phase 1: install without CRM

- Build: `required_apps = ["frappe"]`, `install.setup_crm` runs only when CRM is installed, `overrides.py` and `api.py` import `crm` inside functions only. **FreePBX Telephony Agent** doctype with its controller validation and role fixtures.
- Check automatically: `test_freepbx_telephony_agent.py` checks a bad extension (`30a`, `1`, a duplicate) is refused and a good one saves. A test asserts `freepbx.hooks.required_apps == ["frappe"]`.
- Check by hand: create a fresh site with Frappe and ERPNext only, install the app, confirm `bench --site <site> list-apps` does not show `crm`, open **FreePBX Telephony Agent** in Desk and save one for a test user, then open its List and Report views and see the agent with its extension.

### Phase 2: move the agent and read from it

- Build: the patch from decision 4. `get_sip_config` reads **FreePBX Telephony Agent** instead of **CRM Telephony Agent**. The CRM fork's UI keeps working because the method path and the response shape are the same.
- Check automatically: a test runs the patch twice on a fixture agent and asserts one **FreePBX Telephony Agent** with the same password.
- Check by hand: on `evergro.local` run `bench migrate`, open `/crm`, and confirm the console shows `Ready to make and receive calls!` and a call to extension 302 rings.

### Phase 3: remove the old fields

- Build: the second patch deletes the three custom fields on **CRM Telephony Agent**. `events.validate_agent` and its hook are removed.
- Check automatically: a test asserts the custom fields do not exist after migrate.
- Check by hand: **CRM Telephony Agent** in Desk shows no FreePBX section, and calling from `/crm` still works.

## Tests

- Unit: extension validation, the patch (run twice), `get_sip_config` returns only the caller's own extension and `{"configured": false}` for a user without one.
- Playwright: none yet. Spec 002 adds the first.

## Out of scope

- Any UI in Desk beyond the standard **FreePBX Telephony Agent** form (spec 002).
- Changing the CRM fork (spec 011).

## Open questions

None. Answered on 2026-11-28: One extension per user, as **TP Telephony Agent** does.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Open question answered: One extension per user, as **TP Telephony Agent** does.
- 2026-11-28: Doctype renamed to **FreePBX Telephony Agent** in every spec and doc. Test file and patch names follow. The spec file keeps its name so links still work. Admins use the standard List and Report views.
- 2026-11-28: The "call type" note was an error and is dropped. Added decision 8: ERPNext-only does not install CRM and CRM-only does not install ERPNext. Phases now run back to back.
- 2026-11-28: Phase 0 done, except the PBX extension list and the fresh-site run (both need access). Differs from plan: installing without CRM does not fail, Frappe installs CRM silently because of `required_apps`.
- 2026-11-28: Phase 1 done. `required_apps = ["frappe"]`, `freepbx.services.apps`, `setup_crm` guarded by `is_crm_installed`, doctype **FreePBX Telephony Agent**, role fixtures, and permission hooks so a **FreePBX Agent** reads only their own record. 6 tests pass. Checked in Desk as a **FreePBX Manager** (not System Manager): saved an agent, List and Report views show it. Differs from plan: `api.py` already imported `crm` inside functions, so it did not change. Not done: the fresh ERPNext-only site check, which needs the MariaDB root password. The test on `required_apps` covers the cause.
- 2026-11-28: Phase 2 done. Patch `move_agents_to_freepbx_telephony_agent` ran on `evergro.local`: extension 305 moved with the same password and the **FreePBX Agent** role. `get_sip_config` reads **FreePBX Telephony Agent** and gives the same response. `api.py` was split into `api/softphone.py` and `api/call_log.py` (decision 7, done here because no phase named it), and `api/__init__.py` keeps the old paths. Differs from plan: (a) the patch inserts missing roles from `fixtures/role.json` itself, because fixtures sync after patches and `sync_fixtures` commits, which leaked test data; (b) saving an agent adds the role with `ignore_links`, because the existing user still holds the roles `HD Customer` and `HD Customer Manager`, which no longer exist, and `User.save` failed on them; (c) a disabled agent gets `configured: false`. 14 tests pass. Not done by hand: the `/crm` console check and a call to 302 need a person at the browser with a microphone.
- 2026-11-28: Phase 3 done. Patch `remove_crm_agent_fields` refuses to run while any old agent is not moved. It deletes the three custom fields and the old `freepbx_password` rows in `__Auth`, so the SIP secret is stored in one place only. `events.py`, its hook and the custom field creation in `install.py` are removed. 17 tests pass, and `get_sip_config` still returns extension 305. Differs from plan: our CRM fork defines `freepbx_extension` and `freepbx_password` in its own **CRM Telephony Agent** JSON, so Desk still shows those two fields (now empty and unused) until spec 011. The hand check "shows no FreePBX section" cannot pass on the fork. The patch test for the move skips on upstream CRM, where those fields no longer exist.
- Still to check by hand: (1) on a fresh ERPNext-only site, `install-app freepbx` does not install CRM (needs the MariaDB root password); (2) `/crm` console shows `Ready to make and receive calls!` and a call to 302 rings (needs a browser with a microphone).
