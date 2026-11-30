# Frappe PBX

Browser calling for Frappe on FreePBX (Asterisk). Staff call and answer anyone from ERPNext Desk or Frappe CRM, and every call, including calls made on a desk phone, ends up in one call history linked to the right person and user.

Start with [`docs/index.md`](docs/index.md). Contributors and agents read [`AGENTS.md`](AGENTS.md), [`ARCHITECTURE.md`](ARCHITECTURE.md) and [`specs/`](specs/README.md).

## What it does

- A softphone card, a phone icon with **Available** and **Away**, and click to call on phone fields, in ERPNext Desk (`/app`) and in Frappe CRM (`/crm`).
- CRM's own **Make a Call** buttons use the softphone. CRM runs upstream `frappe/crm` with no fork and no changed file.
- Each call is saved as an ERPNext **Call Log**, mirrored to **CRM Call Log** when CRM is installed, with notes, outcome and tasks.
- A **Calls** tab on Customer, Supplier, Lead and Contact.
- The scheduler pulls the PBX's call records (CDR) and recordings, so calls made outside Frappe are in the history too, and asks the user to classify unknown numbers.

The browser registers with FreePBX over a secure WebSocket (SIP.js and WebRTC), so audio goes straight between the browser and the PBX. Frappe hands out each user's own SIP details and writes the call record.

## Install

The app needs Frappe v15. ERPNext and CRM are optional, in any combination. CRM comes from upstream:

```bash
cd ~/frappe-bench
bench get-app https://github.com/frappe/crm --branch main
bench get-app https://github.com/evergro/frappe_freepbx
bench --site your-site.local install-app crm
bench --site your-site.local install-app freepbx
bench --site your-site.local migrate
bench build --app crm --app freepbx
```

Leave out `crm` for a site without CRM. The full steps, tests and fixes are in [Run it locally](docs/development/run-locally.md).

## Configure

1. In Desk, open **FreePBX Settings**, tick **Enabled** and set the **PBX Domain**. The WebSocket URL is `wss://<domain>:8089/ws`.
2. Add a **FreePBX Telephony Agent** for each person who calls: the user, the WebRTC extension (2 to 8 digits, one agent per extension) and the extension's SIP password. Never share an extension between people.
3. The user reloads Desk or `/crm`. The phone icon shows a green dot when the extension is registered.

See [Set up an extension](docs/guides/set-up-an-extension.md). The SIP password is stored encrypted and is sent only to its own user's browser.

## FreePBX requirements

FreePBX must be configured to support WebRTC calling.

The following settings are required for the browser extension:

| Setting | Requirement |
|---|---|
| SIP driver | PJSIP |
| Transport | WebSocket / WSS |
| WebSocket endpoint | TCP 8089 |
| WebRTC | Enabled |
| AVPF | Enabled |
| ICE | Enabled |
| RTCP Multiplexing | Enabled |
| Media encryption | DTLS-SRTP |
| DTLS certificate | Valid certificate for the PBX domain |
| RTP | UDP ports 10000–20000 |
| External media address | Correct public IP configuration |
| ICE host candidates | Correct private/public address mapping |

The PBX must also have:
- At least one configured WebRTC extension per agent.
- A working outbound route for external calls.
- A configured SIP trunk for external telephone numbers.
- Appropriate inbound routes for receiving external calls.

Internal extension-to-extension calls do not require a SIP trunk.

The PBX also needs a WebRTC extension for each agent, an outbound route and a trunk for outside numbers, and inbound routes for incoming calls. Browsers allow the microphone only on HTTPS or `localhost`.

## Develop

| Task | Command |
| :--- | :--- |
| Build the softphone | `bench build --app freepbx` |
| Lint | `ruff check .` and `ruff format --check .` |
| Backend tests | `bench --site evergro.local run-tests --app freepbx` |
| End-to-end tests | `yarn e2e`, see [`tests/e2e/README.md`](tests/e2e/README.md) |

Never change the PBX, its firewall, trunks or dialplan without the owner's go-ahead.
