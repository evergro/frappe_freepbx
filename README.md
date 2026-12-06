<div align="center">

<h1>FreePBX for Frappe</h1>

**Call and answer customers from the browser, and keep every call in one history**

</div>

FreePBX for Frappe puts a softphone in ERPNext Desk and in Frappe CRM, connected to your own FreePBX (Asterisk). Staff call and answer anyone from the browser. Every call, including calls made on a desk phone, is saved in Frappe and linked to the right person and the right user.

<picture>
  <source srcset="docs/images/guides/softphone-matched-customer-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="docs/images/guides/softphone-matched-customer-light.webp" alt="The dark softphone card in the corner of ERPNext Desk during a call with a supplier contact, showing the number, the call timer, the mute, hold, keypad, notes and hang up buttons and a notes box">
</picture>

## What it does

- **Browser softphone.** A draggable call card with Accept, Reject, mute, hold, keypad and transfer. The browser talks to FreePBX directly over a secure WebSocket, so audio never passes through the Frappe server.
- **Desk and CRM.** The same phone works in ERPNext Desk (`/app`) and in upstream Frappe CRM (`/crm`), and CRM's own **Make a Call** buttons use it. CRM is optional and is not changed.
- **A phone panel.** A phone icon in the navbar with **Available** and **Away**, a dial pad and your recent calls. Away turns on Do Not Disturb, so neither the browser nor the desk phone rings.
- **One call history.** Each call is saved as an ERPNext **Call Log**, copied to **CRM Call Log** when CRM is installed, with notes, an outcome and follow-up tasks. A **Calls** tab on Customer, Supplier, Lead and Contact lists every call with that person.
- **Desk phone calls too.** Every 5 minutes the scheduler reads FreePBX's call records (CDR) and recordings, and asks the user to classify numbers nobody has.
- **A manager view.** A **Calls** workspace shows agents available, calls today, missed calls not called back, and call history sync health.

<picture>
  <source srcset="docs/images/guides/calls-tab-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="docs/images/guides/calls-tab-light.webp" alt="The Calls tab on a Supplier form listing a missed call and an outgoing call of one minute, each with a Call back button, and the call timeline below">
</picture>

<picture>
  <source srcset="docs/images/guides/calls-dashboard-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="docs/images/guides/calls-dashboard-light.webp" alt="The Calls workspace with tiles for agents available and away, numbers to classify, calls today, this week and this month, and average answer and talk time">
</picture>

## Installation

You need a bench with Frappe v15 and a FreePBX that you may add a WebRTC extension to. ERPNext and CRM are optional, in any combination. The app requires only Frappe.

```bash
cd ~/frappe-bench
bench get-app https://github.com/frappe/crm --branch main   # optional, leave out for a site without CRM
bench get-app https://github.com/evergro/frappe_freepbx
bench --site your-site.local install-app crm                 # optional
bench --site your-site.local install-app freepbx
bench --site your-site.local migrate
bench build --app freepbx
```

If you installed CRM, build it too with `bench build --app crm --app freepbx`. Then check these:

| Need | Why |
| :--- | :--- |
| FreePBX with PJSIP and a WebRTC extension for each person | The browser registers as that extension over `wss://<domain>:8089/ws`, with ICE, AVPF, RTCP multiplexing and DTLS-SRTP, and a valid certificate for the PBX domain |
| UDP ports 10000 to 20000 reachable from the browsers, with the right external media address | Audio goes straight between the browser and the PBX |
| HTTPS, or `localhost`, for the Frappe site | Browsers allow the microphone only there |
| An outbound route and a trunk, and inbound routes | Only for calls to and from outside numbers. Calls between extensions need neither |
| The scheduler running (`bench enable-scheduler`) | The call history sync is a 5 minute scheduled job |
| Read access to FreePBX's CDR database (MySQL, default `asteriskcdrdb`) and, for recordings, its private recordings URL | Only for call history from desk phones and for recordings. Browser calls work without it |

The app does not use Asterisk's AMI, and it reads no keys from `site_config.json`: everything is set in **FreePBX Settings**. The app never changes the PBX, so make PBX changes yourself. [Run it locally](docs/development/run-locally.md) has the full steps and fixes, and [How a call works](docs/introduction/how-it-works.md) explains the parts.

To try it:

1. Open **FreePBX Settings** in Desk, tick **Enabled**, set **PBX Domain** and save.
2. Open **FreePBX Telephony Agent**, add one for your user with the extension (2 to 8 digits) and its SIP password. Never share an extension between people.
3. Reload Desk. The phone icon shows a green dot when the extension is registered. Call another extension.

<picture>
  <source srcset="docs/images/guides/telephony-agent-form-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="docs/images/guides/telephony-agent-form-light.webp" alt="A saved FreePBX Telephony Agent for a demo user with extension 9399, a hidden password, Enabled ticked, Availability Available and Call Receiving Device Computer">
</picture>

See [Set up an extension](docs/guides/set-up-an-extension.md). The SIP password is stored encrypted and is sent only to its own user's browser.

## Configuration

Settings live in the **FreePBX Settings** single doctype (`/app/freepbx-settings`). Each field is described in [Doctypes and fields](docs/reference/doctypes.md).

| Field | What it holds | Default |
| :--- | :--- | :--- |
| **Enabled** | Turns FreePBX on as a calling medium | Off |
| **PBX Domain**, **WebSocket URL** | The host agents register against. The URL is `wss://<domain>:8089/ws` when left empty | Empty |
| **STUN Server** | Helps browsers find a media path | `stun:stun.l.google.com:19302` |
| **Country Code**, **National Prefix**, **International Prefix** | How numbers are dialled | `27`, `0`, `00` |
| **Match Digits** | How many trailing digits identify a number | `9` |
| **Confirm Before Calling** | Ask before a click on a phone number starts a call | On |
| **Transfer Targets** | Ring groups and queues offered under Transfer | Empty |
| **DND On Code**, **DND Off Code**, **DND Toggle Code** | The FreePBX codes behind **Away** and **Available** | `*78`, `*79`, `*76` |
| **Sync Call History** | Reads FreePBX's CDR every 5 minutes | Off |
| **Database Host**, **Port**, **Name**, **User**, **Password** | The CDR database login. Use a read-only user | Port `3306`, name `asteriskcdrdb` |
| **PBX Time Zone**, **Fallback User** | The zone FreePBX writes times in, and who gets calls on extensions with no agent | `UTC`, `Administrator` |
| **Recordings URL**, **User**, **Password** | The PBX's private recordings folder | Empty |

Call history is explained in [Sync call history](docs/guides/call-history.md). The optional AI receptionist has its own **AI Receptionist Settings**, see [AI receptionist](docs/guides/ai-receptionist.md).

## Documentation

Start with [`docs/index.md`](docs/index.md). It has a guide for each screen, a reference for API methods and doctypes, and development pages.

## Contributing

Read [`AGENTS.md`](AGENTS.md), [`ARCHITECTURE.md`](ARCHITECTURE.md) and [`specs/`](specs/README.md), then [First contribution](docs/development/first-contribution.md). Work on a branch, and run these before you commit.

| Task | Command |
| :--- | :--- |
| Build the softphone | `bench build --app freepbx` |
| Lint | `ruff check .` and `ruff format --check .` |
| Backend tests | `bench --site your-site.local run-tests --app freepbx` |
| End-to-end tests | `yarn e2e`, see [`tests/e2e/README.md`](tests/e2e/README.md) |

## License

FreePBX for Frappe is open source under the GNU Affero General Public License v3.0 only (`AGPL-3.0-only`). Copyright (C) 2026 Evergro Landscapers. The full text is in [`license.txt`](license.txt).

In plain English, if you reuse this app:

- You may use, study, change and share it, including for commercial work, at no charge.
- If you share a copy, modified or not, you must pass on the same licence and the source code.
- If you change it and let other people use it over a network, for example as a hosted service or inside a hosted Frappe site, you must offer those users the complete source of your modified version. Running it as a service counts. This is what separates the AGPL from the ordinary GPL.
- Using the app unchanged inside your own company, with no outside users, does not oblige you to publish anything.
- Anything you build that is a combined work with this app falls under the same terms. Read section 13 of the licence for the exact rule.

This licence covers this repository only. Frappe, Frappe CRM and FreePBX (the phone system) are separate projects with their own licences, and nothing here changes them. Libraries bundled by the build, such as `sip.js` (MIT) and Vue (MIT), keep their own licences, which are compatible with the AGPL.

This is a plain summary, not legal advice. The licence text is what binds you.
