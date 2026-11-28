---
title: Set up an extension
---
Give a staff member a browser phone by linking their Frappe user to a WebRTC extension on FreePBX. An admin does this once per user.

To find it: **Desk** > search **FreePBX Settings**, then **FreePBX Telephony Agent** (`/app/freepbx-telephony-agent`). You need **System Manager** or **FreePBX Manager**.

## 1. Before you start

- The extension exists on FreePBX with the WebRTC options (see [How a call works](../introduction/how-it-works.md)) and you know its SIP secret.
- The user has a Frappe login.
- You use the site over HTTPS or `localhost`.

## 2. Turn on FreePBX

1. Open **FreePBX Settings**.
2. Tick **Enabled**.
3. Enter **PBX Domain**: `pbx.landscapers.evergro.co.za`. **WebSocket URL** fills itself when you save.
4. Keep the dialing rules (**Country Code** `27`, **National Prefix** `0`, **International Prefix** `00`) unless you are outside South Africa.
5. Click **Save**.

If the WebSocket URL does not start with `wss://`, saving fails with **The WebSocket URL must start with wss://**.

## 3. Give the user the extension

1. Open **FreePBX Telephony Agent** and click **Add FreePBX Telephony Agent**.
2. Pick the **User**.
3. Enter **Extension**, for example `305`, and **Extension Password**.
4. Leave **Enabled** ticked and **Call Receiving Device** on **Computer**.
5. Click **Save**.

<picture>
  <source srcset="../images/guides/telephony-agent-form-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/telephony-agent-form-light.webp" alt="A saved FreePBX Telephony Agent for Agent One with extension 9399, a hidden password, Enabled ticked, Availability Available and Call Receiving Device Computer">
</picture>

An extension that is not 2 to 8 digits fails with **The extension must be 2 to 8 digits, for example 305.** An extension already given to someone else fails with **Extension 305 is already assigned to …**. Saving gives the user the **FreePBX Agent** role.

The List view (`/app/freepbx-telephony-agent`) shows every agent with their extension and availability. The Report view shows all fields.

## 4. What happens next

The user reloads `/crm`. The browser console shows **Ready to make and receive calls!** and the browser asks for the microphone on the first call.

## 5. Related pages

- [How a call works](../introduction/how-it-works.md)
- [Doctypes and fields](../reference/doctypes.md)
