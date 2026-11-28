# Standalone app and FreePBX Telephony

Date: 2026-11-28
Status: **Draft.** Every other spec depends on this one.

## Problem

The app has `required_apps = ["crm"]`, keeps each user's extension in custom fields on **CRM Telephony Agent** and imports `crm` at module level. A site with ERPNext only cannot install it, so staff cannot call customers or suppliers without first making them CRM leads.

## Goal

- `bench install-app freepbx` works on a site with Frappe only, ERPNext only, CRM only, or both.
- An admin gives a user an extension on a **FreePBX Telephony** record in Desk.
- The existing extension 305 keeps working on `evergro.local`, moved over by a patch.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Required apps | `["frappe"]`. ERPNext and CRM are detected with `"erpnext" in frappe.get_installed_apps()`, wrapped once in `freepbx.services.apps` (`is_erpnext_installed`, `is_crm_installed`) |
| 2 | Agent record | New doctype **FreePBX Telephony**, named by `user`, shaped like `frappe/telephony`'s **TP Telephony Agent** (`user`, `user_name`, `call_receiving_device`), plus `extension`, `extension_password`, `enabled`, `availability` |
| 3 | Validation | Moves from `events.validate_agent` on **CRM Telephony Agent** into the **FreePBX Telephony** controller: digits only, 2 to 8 long, unique |
| 4 | Data move | Patch `freepbx.patches.v0_2.move_agents_to_freepbx_telephony` copies `freepbx_extension` and `freepbx_password` (with `get_password`) into **FreePBX Telephony**. Skips users that already have one, so it is safe to run twice |
| 5 | Old custom fields | Deleted by a second patch only after the first has copied them. The CRM select options (`FreePBX` on `telephony_medium`) stay until spec 008 |
| 6 | Roles | Fixtures `FreePBX Agent` and `FreePBX Manager`. Saving an enabled **FreePBX Telephony** adds `FreePBX Agent` to the user |
| 7 | API split | `freepbx/api.py` becomes `freepbx/api/softphone.py` (`get_sip_config`) and `freepbx/api/call_log.py`. The old dotted paths stay as thin wrappers until spec 011 removes the fork that calls them |

## Data

Adds **FreePBX Telephony**, roles `FreePBX Agent` and `FreePBX Manager`. Reads **CRM Telephony Agent** once in the patch. See `data-model.md`.

## Phases

### Phase 0: check the site

- List **CRM Telephony Agent** records with a `freepbx_extension` on `evergro.local`, and the extension numbers in use on the PBX.
- Confirm `bench --site <new site> install-app freepbx` fails today on a site without CRM, and record the error.

### Phase 1: install without CRM

- Build: `required_apps = ["frappe"]`, `install.setup_crm` runs only when CRM is installed, `overrides.py` and `api.py` import `crm` inside functions only. **FreePBX Telephony** doctype with its controller validation and role fixtures.
- Check automatically: `test_freepbx_telephony.py` checks a bad extension (`30a`, `1`, a duplicate) is refused and a good one saves. A test asserts `freepbx.hooks.required_apps == ["frappe"]`.
- Check by hand: create a fresh site with Frappe and ERPNext only, install the app, open **FreePBX Telephony** in Desk and save one for a test user.

### Phase 2: move the agent and read from it

- Build: the patch from decision 4. `get_sip_config` reads **FreePBX Telephony** instead of **CRM Telephony Agent**. The CRM fork's UI keeps working because the method path and the response shape are the same.
- Check automatically: a test runs the patch twice on a fixture agent and asserts one **FreePBX Telephony** with the same password.
- Check by hand: on `evergro.local` run `bench migrate`, open `/crm`, and confirm the console shows `Ready to make and receive calls!` and a call to extension 302 rings.

### Phase 3: remove the old fields

- Build: the second patch deletes the three custom fields on **CRM Telephony Agent**. `events.validate_agent` and its hook are removed.
- Check automatically: a test asserts the custom fields do not exist after migrate.
- Check by hand: **CRM Telephony Agent** in Desk shows no FreePBX section, and calling from `/crm` still works.

## Tests

- Unit: extension validation, the patch (run twice), `get_sip_config` returns only the caller's own extension and `{"configured": false}` for a user without one.
- Playwright: none yet. Spec 002 adds the first.

## Out of scope

- Any UI in Desk beyond the standard **FreePBX Telephony** form (spec 002).
- Changing the CRM fork (spec 011).

## Open questions

None. Answered on 2026-11-28: One extension per user, as **TP Telephony Agent** does.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Open question answered: One extension per user, as **TP Telephony Agent** does.
