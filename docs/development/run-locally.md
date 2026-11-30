---
title: Run it locally
---
How to get the app running on your own bench with Frappe v15, and make a test call to the PBX.

## 1. Before you start

- A Frappe v15 bench at `~/frappe-bench` with a site, for example `evergro.local`, and ERPNext installed.
- A WebRTC extension on FreePBX and its password. Ask the admin. Never write it in a file in the repo.
- Chrome or Firefox on `http://localhost:8000` or HTTPS, so the microphone works.

## 2. Install the apps

CRM comes from upstream `frappe/crm`, with no fork and no change to its files. The app installs without CRM too.

```bash
# ~/frappe-bench
bench get-app https://github.com/frappe/crm --branch main
bench get-app https://github.com/evergro/frappe_freepbx
bench --site evergro.local install-app crm
bench --site evergro.local install-app freepbx
bench --site evergro.local migrate
bench build --app crm --app freepbx
```

If the CRM build fails with `Could not load ../../frappe/ui/src`, update Frappe v15 (`cd apps/frappe && git pull`) and build again.

If your bench still has the old fork (`apps/crm` on branch `freepbx` of `evergro/crm`), switch it as spec 011 did on `evergro.local`: back up the site, `git remote add frappe https://github.com/frappe/crm.git`, `git fetch frappe`, `git checkout -b upstream-main frappe/main`, then `yarn install`, `bench build --app crm` and `bench --site <site> migrate`. Switch back with `git checkout freepbx`.

## 3. Configure and call

1. Follow [Set up an extension](../guides/set-up-an-extension.md) for your own user.
2. Open `/crm` or Desk and check the phone icon shows the green **Available** dot.
3. Call another extension, for example `302`. It rings, and a **CRM Call Log** with medium **FreePBX** appears when you hang up.

## 4. Test on a CRM-only site

`evergro.local` has ERPNext and CRM. To check a site with CRM and no ERPNext, use a second v15 bench with its own ports (web 8002), so both benches run at once.

```bash
# ~
bench init frappe-bench-crm --frappe-branch version-15
cd frappe-bench-crm
bench get-app --branch main crm https://github.com/frappe/crm
bench new-site crm.localhost --install-app crm
```

Copy this app in instead of linking it. Frappe's build deletes older files in the app's `public/dist`, so two benches that share one checkout delete each other's bundles, and the phone stops loading in the other bench.

```bash
# ~/frappe-bench-crm, after every change in ~/frappe-bench/apps/freepbx
rsync -a --delete --exclude .git --exclude freepbx/public/dist --exclude __pycache__ ~/frappe-bench/apps/freepbx/ apps/freepbx/
bench build --app freepbx
```

The first time, also run `./env/bin/pip install -e apps/freepbx`, add `freepbx` to `sites/apps.txt`, and `bench --site crm.localhost install-app freepbx`. Chrome treats `crm.localhost` as a secure address, so the microphone works without HTTPS.

## 5. Reach the PBX's call history

The CDR sync and recordings (spec 009) need the PBX's database and its private recordings folder. In production Frappe reaches them on the private network. A dev computer reaches them through an SSH tunnel that runs as a systemd user service, with a key that can only forward those two ports.

```ini
# ~/.config/systemd/user/pbx-tunnel.service
[Service]
ExecStart=/usr/bin/ssh -N -i %h/.ssh/pbx_tunnel -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o BatchMode=yes -L 127.0.0.1:13306:127.0.0.1:3306 -L 127.0.0.1:18090:127.0.0.1:8090 ubuntu@92.4.158.99
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
```

Start it with `systemctl --user enable --now pbx-tunnel` and `loginctl enable-linger $USER`, so it runs without a login. The key's public half is in the PBX's `~ubuntu/.ssh/authorized_keys` with `restrict,port-forwarding,permitopen="127.0.0.1:3306",permitopen="127.0.0.1:8090"`. The logins are in `~/.config/evergro/pbx-access.env`. Then fill **FreePBX Settings** as in [Sync call history](../guides/call-history.md).

## 6. Run the checks

| Check | Command |
| :--- | :--- |
| Lint | `ruff check . && ruff format --check .` |
| Backend tests | `bench --site evergro.local run-tests --app freepbx` |
| File tree in `ARCHITECTURE.md` | `python3 scripts/generate_tree.py --check` |
| `/crm` end to end | `yarn e2e tests/e2e/crm-softphone.spec.js`, with the variables in `tests/e2e/README.md`. Add `FREEPBX_E2E_URL=http://crm.localhost:8002` for the CRM-only bench. Run it after every CRM upgrade |

## 7. When it does not work

| You see | Fix |
| :--- | :--- |
| The browser never asks for the microphone | You are on plain HTTP that is not `localhost`. Use `localhost:8000` or HTTPS |
| No FreePBX option in CRM | **FreePBX Settings** is not enabled, or `bench migrate` has not run |
| Registration fails with 401 or 403 | Wrong extension password. Check on the PBX with `pjsip set logger on` |
| One-way or no audio | UDP 10000 to 20000 is blocked, or `ice_host_candidates` is not set on the PBX. Ask the admin |
| The other side cannot hear you, and the microphone button on the phone is red | The browser or the computer stopped the microphone. Click the button to turn it back on |

## 8. Test data

`freepbx/tests/demo_data.py` adds three Suppliers and three Leads ending in **(test)**, each with three past calls for the **Calls** tab. **Greenfield Supplies (test)** and **Naledi Mokoena (test)** have the number `302`, so calling them rings that desk phone. The other numbers are made up, so do not press **Call** on them.

```sh
bench --site evergro.local execute freepbx.tests.demo_data.create --kwargs '{"user": "you@example.com", "extension": "305"}'
bench --site evergro.local execute freepbx.tests.demo_data.delete
```

Running `create` twice adds nothing new.

## 9. Related pages

- [First contribution](first-contribution.md)
- [How a call works](../introduction/how-it-works.md)
