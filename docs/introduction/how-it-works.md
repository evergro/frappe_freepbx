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

**Today** the call log is a **CRM Call Log** and the UI is in our CRM fork. **Planned:** an ERPNext **Call Log** kept in step with **CRM Call Log** (spec 007), and a scheduled job that also logs calls made on desk phones (spec 009).

> **Note:** Browsers allow the microphone only on HTTPS or on `localhost`. On another plain HTTP address the browser never asks for the microphone, and calls fail.

## Related pages

- [What is the FreePBX app](what-is-the-app.md)
- [Run it locally](../development/run-locally.md)
- [`ARCHITECTURE.md`](../../ARCHITECTURE.md)
