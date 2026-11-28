# End-to-end tests

Playwright tests against a running site. Each test skips itself when the setting it needs is missing, so `yarn e2e` runs anywhere.

| Variable | Needed by | Value |
| :--- | :--- | :--- |
| `FREEPBX_E2E_URL` | all | Site URL. Default `http://evergro.local:8000` |
| `FREEPBX_E2E_USER`, `FREEPBX_E2E_PASSWORD` | all | A user with an enabled **FreePBX Telephony Agent** and read access to Customer |
| `FREEPBX_E2E_CUSTOMER` | click to call | A Customer whose primary contact has a mobile number that is safe to ring |
| `FREEPBX_E2E_WSS` | tests that make real calls | Any value. Set it only when the user's extension can register with the PBX |

```sh
FREEPBX_E2E_USER=... FREEPBX_E2E_PASSWORD=... FREEPBX_E2E_CUSTOMER="..." yarn e2e
```

Chromium starts with a fake microphone, so no audio device is needed.
