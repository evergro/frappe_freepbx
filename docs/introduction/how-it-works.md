---
title: How a call works
---
A call never passes through the Frappe server. The browser talks to FreePBX directly, and Frappe only hands out the user's SIP details and writes down what happened.

## The parts

| Part | What it does |
| :--- | :--- |
| FreePBX (Asterisk) | The phone system. It connects extensions to each other and to outside numbers through the trunk |
| WebRTC extension | An extension set up for browsers: PJSIP with ICE, AVPF, RTCP mux and DTLS-SRTP encryption. Our test extension is 305 |
| Secure WebSocket | The browser sends SIP messages to `wss://pbx.landscapers.evergro.co.za:8089/ws`. Audio goes over UDP ports 10000 to 20000 |
| SIP.js | The JavaScript library in the browser that registers the extension and runs each call |
| Frappe | Stores the PBX settings and each user's extension, and saves a call record for each call |

## A call, step by step

1. When the page loads, the browser asks Frappe for its SIP details (`get_sip_config`). Frappe answers with the logged-in user's own extension and password, never anyone else's.
2. The browser registers the extension with FreePBX over the secure WebSocket.
3. The user clicks **Call**. The browser asks Frappe to create a call log, then sends the call to FreePBX.
4. As the call rings, is answered and ends, the browser tells Frappe the new status. Frappe takes the times from its own clock and never moves a call back to an earlier status.

The call log is an ERPNext **Call Log**, or a **CRM Call Log** on a site without ERPNext. With both apps installed, the two are kept in step both ways with the same id: a call made in Desk shows on the CRM Lead or Deal with that number, and a call logged in CRM shows on the Customer, Supplier, Lead or Contact in Desk (spec 007). Deleting one never deletes the other. **Planned:** a scheduled job that also logs calls made on desk phones (spec 009).

## What happens in CRM today

The phone is `FreePBXCallUI.vue` in our CRM fork (`evergro/crm`, branch `freepbx`). CRM's own `CallUI.vue` is edited to mount it next to Twilio and Exotel and to offer **FreePBX** as a calling medium.

| Step | What the code does |
| :--- | :--- |
| CRM loads | `setup()` calls `freepbx.api.get_sip_config`, creates a SIP.js `UserAgent` for `sip:<extension>@<domain>` and a `Registerer` that renews every 120 seconds, and reconnects when the WebSocket drops |
| Outgoing | CRM's **Call** button reaches `makeOutgoingCall(number)`. The number is turned into a dial string with the dialing rules, and an `Inviter` sends the call. `freepbx.api.create_call_log` writes a **CRM Call Log** with a random id |
| Incoming | The `UserAgent`'s `onInvite` shows the popup with **Accept** and **Reject**, plays a ringtone (`freepbxTones.js`), and looks up the caller with CRM's `get_contact_by_phone_number` |
| During the call | Timer, mute, a note and a task, saved with CRM's own `add_note_to_call_log` and `add_task_to_call_log` |
| End | `outcome()` turns the SIP result into a status: answered is **Completed**, hung up by us is **Canceled**, SIP 486 or 600 is **Busy**, 408, 480 or 487 is **No Answer**, anything else **Failed**. `freepbx.api.update_call_log` saves it |

The phone never reads the Asterisk `linkedid`, there is no hold, keypad or transfer, and nothing runs in ERPNext Desk.

> **Note:** Browsers allow the microphone only on HTTPS or on `localhost`. On another plain HTTP address the browser never asks for the microphone, and calls fail.

## Related pages

- [What is the FreePBX app](what-is-the-app.md)
- [Run it locally](../development/run-locally.md)
- [`ARCHITECTURE.md`](../../ARCHITECTURE.md)
