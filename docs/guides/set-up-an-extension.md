---
title: Set up an extension
---
Give a staff member a browser phone by linking their Frappe user to a WebRTC extension on FreePBX. An admin does this once per user.

To find it: **Desk** > search **FreePBX Settings**, then **CRM Telephony Agent** (`/app/crm-telephony-agent`).

## 1. Before you start

- The extension exists on FreePBX with the WebRTC options (see [How a call works](../introduction/how-it-works.md)) and you know its SIP secret.
- The user has a Frappe login and a **CRM Telephony Agent** record.
- You use the site over HTTPS or `localhost`.

## 2. Turn on FreePBX

1. Open **FreePBX Settings**.
2. Tick **Enabled**.
3. Enter **PBX Domain**: `pbx.landscapers.evergro.co.za`. **WebSocket URL** fills itself when you save.
4. Keep the dialing rules (**Country Code** `27`, **National Prefix** `0`, **International Prefix** `00`) unless you are outside South Africa.
5. Click **Save**.

If the WebSocket URL does not start with `wss://`, saving fails with **The WebSocket URL must start with wss://**.

## 3. Give the user the extension

1. Open the user's **CRM Telephony Agent**.
2. In the **FreePBX** section, enter **FreePBX Extension**, for example `305`, and **FreePBX Extension Password**.
3. Set **Default Medium** to **FreePBX** if this is their main phone.
4. Click **Save**.

An extension that is not 2 to 8 digits fails with **The FreePBX extension must be 2-8 digits**. An extension already given to someone else fails with **Extension 305 is already assigned to …**.

> **Note:** **Planned (spec 001):** the extension moves to its own **FreePBX Telephony Agent** record, so it works without CRM. A patch moves existing extensions over.

## 4. What happens next

The user reloads `/crm`. The browser console shows **Ready to make and receive calls!** and the browser asks for the microphone on the first call.

## 5. Related pages

- [How a call works](../introduction/how-it-works.md)
- [Doctypes and fields](../reference/doctypes.md)
