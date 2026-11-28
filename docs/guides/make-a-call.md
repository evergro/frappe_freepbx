---
title: Make a call from Desk
---
Call a number from ERPNext Desk (`/app`) in the browser. You need a **FreePBX Telephony Agent** record with **Enabled** ticked (see [Set up an extension](set-up-an-extension.md)).

## 1. Before you start

- Open `/app` in one tab. The browser registers your extension when the page loads, and the console shows **FreePBX: Ready to make and receive calls!**
- Allow the microphone when the browser asks, on your first call.

## 2. Call a number

1. Open the person: a **Contact** or **Lead**, or the **Address & Contact** tab of a **Customer** or **Supplier**.
2. Click the phone icon next to the number. On a Customer or Supplier it sits next to **Mobile No**.

<picture>
  <source srcset="../images/guides/customer-call-icon-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/customer-call-icon-light.webp" alt="The Address and Contact tab of the demo customer Thabo Nkosi with a phone icon at the right of Mobile No 082 555 9871">
</picture>

3. The softphone card opens at the bottom right and shows **Calling**, then **Ringing**, then **On call** with a timer once the other side answers. It shows the person's name and **Matched … on the last 9 digits of …** when the number belongs to someone in Frappe.
4. Click **Hang up** to end the call.

<picture>
  <source srcset="../images/guides/softphone-matched-customer-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-matched-customer-light.webp" alt="The softphone card showing On call, Thabo Nkosi (demo), a timer at 0:42, the line Matched Thabo Nkosi (demo) on the last 9 digits of 082 555 9871, and a red Hang up button">
</picture>

A number like `+27 82 555 0142` is dialed as `0825550142`, using the dialing rules in **FreePBX Settings**. To call a number that is not in Frappe, run `freepbx.softphone.call("302")` in the browser console. The dial pad comes in spec 006.

<picture>
  <source srcset="../images/guides/softphone-on-call-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-on-call-light.webp" alt="The softphone card at the bottom right of Desk showing On call, extension 302, a timer at 1:05 and a red Hang up button">
</picture>

The card shows **Call ended**, **Busy**, **No answer**, **Failed** or **Canceled** for three seconds, then closes.

## 3. What is saved

Every call writes an ERPNext **Call Log** with you in **Employee User Id**, the extension in **Medium**, and the status, start and end time and talk time. It links every Contact, Lead, Customer and Supplier whose number ends in the same 9 digits (**Match Digits** in **FreePBX Settings**), so the call shows on each of their timelines. Without ERPNext, it writes a **CRM Call Log**. You can read your own Call Logs because the **FreePBX Agent** role has read access.

## 4. Related pages

- [Set up an extension](set-up-an-extension.md)
- [API methods](../reference/api.md)
