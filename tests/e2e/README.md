# End-to-end tests

Playwright tests against a running site. Each test skips itself when the setting it needs is missing, so `yarn e2e` runs anywhere.

| Variable | Needed by | Value |
| :--- | :--- | :--- |
| `FREEPBX_E2E_URL` | all | Site URL. Default `http://evergro.local:8000` |
| `FREEPBX_E2E_USER`, `FREEPBX_E2E_PASSWORD` | all | A user with an enabled **FreePBX Telephony Agent** and read access to Customer and Supplier. The due date test mocks the SIP details, so it needs no PBX |
| `FREEPBX_E2E_CUSTOMER` | click to call | A Customer whose primary contact has a mobile number that is safe to ring |
| `FREEPBX_E2E_SUPPLIER` | Calls tab | A Supplier. The tests add two Call Logs to it and delete them after, and change the user's own time zone and set it back, so the user needs System Manager |
| `FREEPBX_E2E_WSS` | tests that make real calls | The PBX WebSocket, for example `wss://pbx.landscapers.evergro.co.za:8089/ws`. Set it only when the user's extension can register with the PBX |
| `FREEPBX_E2E_DOMAIN` | incoming call | The PBX domain |
| `FREEPBX_E2E_EXTENSION` | incoming call | The logged-in user's extension, which the far end calls |
| `FREEPBX_E2E_CALLER_EXTENSION`, `FREEPBX_E2E_CALLER_PASSWORD` | incoming call | A second WebRTC extension that plays the caller. The card shows the caller ID name the PBX holds for it, or `Sales: <extension>` when the PBX keeps the SIP name |
| `FREEPBX_E2E_TRANSFER_TARGET` | transfer | A ring group label or colleague name exactly as the **Transfer** list shows it, safe to ring |
| `FREEPBX_E2E_RECORDING_FILE` | recording | A recording file name on the PBX, for example `out-0715550187-305-20261129-074234-1795938154.185.wav`. Needs `FREEPBX_E2E_SUPPLIER` and the **Recordings URL** in **FreePBX Settings** reachable from the site. The test adds a Call Log for the user and deletes it after |
| (none more) | classify | `classify.spec.js` needs only the login. The user needs **Sales User** to make a Lead. It makes no real call, and deletes the Lead, its Contact, the calls and the question after |
| `FREEPBX_E2E_BENCH`, `FREEPBX_E2E_SITE` | tests that add fake calls | The bench folder (default `~/frappe-bench`) and site (default `evergro.local`). Staff can't delete call logs, so the tests delete their fake calls with `bench execute` as Administrator. Run the tests on the bench's own machine |
| `FREEPBX_E2E_CRM_NUMBER` | CRM **Make a Call** | A number that is safe to call from a test CRM lead. `*43`, FreePBX's echo test, rings nobody. The test adds the lead and deletes it and its call after |

```sh
FREEPBX_E2E_USER=... FREEPBX_E2E_PASSWORD=... FREEPBX_E2E_CUSTOMER="..." yarn e2e
```

The tests run one at a time (`workers: 1`), because they all register one extension. A cold page takes up to 10 seconds to register, so `expect` waits 20 seconds. Recent Chromium ignores `--unsafely-treat-insecure-origin-as-secure` for `evergro.local`, so set `FREEPBX_E2E_URL=http://localhost:8000`, which Chromium treats as secure and Frappe serves as the only site.

Chromium starts with a fake microphone, so no audio device is needed. It treats the site URL as a secure origin, because the microphone needs one and a dev site is plain http. The far end of an incoming call is a second page running SIP.js straight from `node_modules`.

The no-answer test waits up to 100 seconds for the PBX to stop ringing.

`crm-softphone.spec.js` checks our phone on `/crm`. Point `FREEPBX_E2E_URL` at a site with upstream CRM (see [Run it locally](../../docs/development/run-locally.md)), and run it after every CRM upgrade.
