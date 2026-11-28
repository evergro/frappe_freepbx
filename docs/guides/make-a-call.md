---
title: Make a call from Desk
---
Call a number from ERPNext Desk (`/app`) in the browser. You need a **FreePBX Telephony Agent** record with **Enabled** ticked (see [Set up an extension](set-up-an-extension.md)).

## 1. Before you start

- Open `/app` in one tab. The browser registers your extension when the page loads, and the console shows **FreePBX: Ready to make and receive calls!**
- Allow the microphone when the browser asks, on your first call.

## 2. Call a number

1. Open the browser console.
2. Run `freepbx.softphone.call("302")` with the number or extension to call. A number like `+27 82 555 0142` is dialed as `0825550142`, using the dialing rules in **FreePBX Settings**.
3. The softphone card opens at the bottom right and shows **Calling**, then **Ringing**, then **On call** with a timer once the other side answers.
4. Click **Hang up** to end the call.

<picture>
  <source srcset="../images/guides/softphone-on-call-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-on-call-light.webp" alt="The softphone card at the bottom right of Desk showing On call, extension 302, a timer at 1:05 and a red Hang up button">
</picture>

The card shows **Call ended**, **Busy**, **No answer**, **Failed** or **Canceled** for three seconds, then closes.

> **Note:** **Planned (spec 002 phase 2):** a call icon next to phone numbers in Desk starts the call, so you do not need the console.

## 3. What is saved

Every call writes an ERPNext **Call Log** with you in **Employee User Id**, the extension in **Medium**, and the status, start and end time and talk time. Without ERPNext, it writes a **CRM Call Log**. You can read your own Call Logs because the **FreePBX Agent** role has read access.

## 4. Related pages

- [Set up an extension](set-up-an-extension.md)
- [API methods](../reference/api.md)
