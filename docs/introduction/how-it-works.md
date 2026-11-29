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

## What happens in CRM

CRM's `/crm` page runs the same phone as Desk, without any change to CRM's files (spec 008).

| Step | What the code does |
| :--- | :--- |
| Page | `freepbx.crm_page.CRMPage`, a `page_renderer` hook, answers `/crm` and every `/crm/...` link. It renders CRM's own page, and for a user with an extension adds `crm_softphone_theme.bundle.css` and `crm_softphone.bundle.js` before `</body>` |
| Start | The bundle waits for CRM's Vue app to mount, asks `get_sip_config`, and starts the same phone and card as Desk (`start_phone.js`). Server calls go through `fetch` with CRM's CSRF token, and messages show in a small alert of our own, because `/crm` has no Desk |
| Call buttons | Every CRM **Make a Call** button calls `makeCall` in CRM's Pinia store `crm-global`, which runs what `setMakeCall` set last. `crm/bridge.js` sets our phone there, and sets it again each time CRM's own `CallUI.vue` sets its Twilio and Exotel router. `freepbx.overrides.is_call_integration_enabled` reports `freepbx` for users with an extension, so CRM shows the buttons. If the store is missing after a CRM upgrade, the console says **FreePBX: CRM call buttons not found, CRM version x** and the phone still takes calls |
| Phone panel | `crm/phone_panel.js` puts the Desk phone panel (`PhonePanel.vue`) right after CRM's `#app-header`, and puts it back when CRM draws its layout again. The page passes how to open a recent call (CRM's **Call Logs** page) and how to show its date. The confirm before a call is CRM's own `$dialog` |
| Calls | Incoming calls ring in `/crm`, and the card, call record, notes and tasks work as in Desk. One phone serves all Desk and CRM tabs. On a site without ERPNext, `start_call` points the **CRM Call Log** at the CRM Lead or Deal with the number, found with CRM's own `get_contact_by_phone_number` |

Until spec 011, `evergro.local` still runs our CRM fork. Its own phone (`FreePBXCallUI.vue`) stands down when ours is on the page, so the extension is never registered twice.

> **Note:** Browsers allow the microphone only on HTTPS or on `localhost`. On another plain HTTP address the browser never asks for the microphone, and calls fail.

## Related pages

- [What is the FreePBX app](what-is-the-app.md)
- [Run it locally](../development/run-locally.md)
- [`ARCHITECTURE.md`](../../ARCHITECTURE.md)
