---
title: Run it locally
---
How to get the app running on your own bench with Frappe v15, and make a test call to the PBX.

## 1. Before you start

- A Frappe v15 bench at `~/frappe-bench` with a site, for example `evergro.local`, and ERPNext installed.
- A WebRTC extension on FreePBX and its password. Ask the admin. Never write it in a file in the repo.
- Chrome or Firefox on `http://localhost:8000` or HTTPS, so the microphone works.

## 2. Install the apps

Today the softphone UI lives in our CRM fork, so CRM comes from the fork's `freepbx` branch.

```bash
# ~/frappe-bench
bench get-app https://github.com/evergro/crm --branch freepbx
bench get-app https://github.com/evergro/frappe_freepbx
bench --site evergro.local install-app crm
bench --site evergro.local install-app freepbx
bench --site evergro.local migrate
bench build --app crm
```

If the CRM build fails with `Could not load ../../frappe/ui/src`, update Frappe v15 (`cd apps/frappe && git pull`) and build again.

> **Note:** **Planned (specs 001 and 011):** the app installs without CRM, and CRM comes from upstream `frappe/crm` with no fork.

## 3. Configure and call

1. Follow [Set up an extension](../guides/set-up-an-extension.md) for your own user.
2. Open `/crm` and check the console shows **Ready to make and receive calls!**.
3. Call another extension, for example `302`. It rings, and a **CRM Call Log** with medium **FreePBX** appears when you hang up.

## 4. Run the checks

| Check | Command |
| :--- | :--- |
| Lint | `ruff check . && ruff format --check .` |
| Backend tests | `bench --site evergro.local run-tests --app freepbx` |
| File tree in `ARCHITECTURE.md` | `python3 scripts/generate_tree.py --check` |

## 5. When it does not work

| You see | Fix |
| :--- | :--- |
| The browser never asks for the microphone | You are on plain HTTP that is not `localhost`. Use `localhost:8000` or HTTPS |
| No FreePBX option in CRM | **FreePBX Settings** is not enabled, or `bench migrate` has not run |
| Registration fails with 401 or 403 | Wrong extension password. Check on the PBX with `pjsip set logger on` |
| One-way or no audio | UDP 10000 to 20000 is blocked, or `ice_host_candidates` is not set on the PBX. Ask the admin |
| The other side cannot hear you, and the microphone button on the phone is red | The browser or the computer stopped the microphone. Click the button to turn it back on |

## 6. Test data

`freepbx/tests/demo_data.py` adds three Suppliers and three Leads ending in **(test)**, each with three past calls for the **Calls** tab. **Greenfield Supplies (test)** and **Naledi Mokoena (test)** have the number `302`, so calling them rings that desk phone. The other numbers are made up, so do not press **Call** on them.

```sh
bench --site evergro.local execute freepbx.tests.demo_data.create --kwargs '{"user": "you@example.com", "extension": "305"}'
bench --site evergro.local execute freepbx.tests.demo_data.delete
```

Running `create` twice adds nothing new.

## 7. Related pages

- [First contribution](first-contribution.md)
- [How a call works](../introduction/how-it-works.md)
