---
title: Make a call from Desk
---
Call a number from ERPNext Desk (`/app`) in the browser. You need a **FreePBX Telephony Agent** record with **Enabled** ticked (see [Set up an extension](set-up-an-extension.md)).

## 1. Before you start

- Open `/app` in one tab. The browser registers your extension when the page loads, and the console shows **FreePBX: Ready to make and receive calls!**
- Allow the microphone when the browser asks, on your first call.

## 2. Call a number

1. Click any phone number link in Desk, or the phone icon next to a number: on a **Contact** or **Lead**, or next to **Mobile No** on the **Address & Contact** tab of a **Customer** or **Supplier**.

<picture>
  <source srcset="../images/guides/customer-call-icon-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/customer-call-icon-light.webp" alt="The Address and Contact tab of the demo customer Thabo Nkosi with a phone icon at the right of Mobile No 082 555 9871">
</picture>

2. Click **Call** in **Call 082 555 9871?**. Your admin can turn this question off with **Confirm Before Calling** in **FreePBX Settings**.

<picture>
  <source srcset="../images/guides/tel-link-confirm-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/tel-link-confirm-light.webp" alt="A Confirm dialog asking Call 0825559871? with Cancel and Call buttons">
</picture>

3. The phone opens at the bottom right with the person's name, the Customer, Supplier or Lead they belong to (for example **Customer: CUST-00042**), and the number. It shows **Calling...**, then **Ringing...**, then a timer once the other side answers. Click **Cancel** to stop a call that has not been answered.
4. During the call, the buttons mute you, put the caller on hold, open the keypad, add a task for you and hang up, and the **Notes** box under them takes your notes (see [During a call](during-a-call.md)). Drag the phone by its top, or click the minimise icon to shrink it to a bar.

<picture>
  <source srcset="../images/guides/softphone-matched-customer-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-matched-customer-light.webp" alt="The dark phone card showing the contact Maria Botha (test), Supplier: Lawn Pro Equipment (test) under it, 0715550187, a timer at 01:14, round mute, hold, keypad, add task and red hang up buttons, and Notes with a note about moving Thursday's cut to Friday">
</picture>

If the microphone button turns red with **Your microphone stopped**, the browser or the computer stopped your microphone and the other side cannot hear you. Click the microphone button to turn it back on.

A number like `+27 82 555 0142` is dialed as `0825550142`, using the dialing rules in **FreePBX Settings**. To call a number that is not shown in Desk, use the dial pad in the [phone panel](phone-panel.md).

When an answered call ends, the phone asks for the outcome and your notes (see [After a call](after-a-call.md)). A call that was not answered shows **Busy**, **No answer**, **Failed** or **Canceled** for three seconds, then closes. Click the close icon to close it sooner.

## 3. What is saved

Every call writes an ERPNext **Call Log** with you in **Employee User Id**, the extension in **Medium**, and the status, start and end time and talk time. It links every Contact, Lead, Customer and Supplier (and, with CRM installed, every CRM Lead and CRM Deal) whose number ends in the same 9 digits (**Match Digits** in **FreePBX Settings**), so the call shows on each of their timelines. Without ERPNext, it writes a **CRM Call Log**. With CRM installed as well, the **Call Log** is copied to a **CRM Call Log** with the same id, linked to the CRM Lead or CRM Deal with that number, and your notes become an **FCRM Note** on that lead or deal, so the call shows in `/crm` too.

<picture>
  <source srcset="../images/guides/crm-lead-call-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/crm-lead-call-light.webp" alt="The Activity tab of the demo CRM lead Naledi Mokoena in /crm, showing Lerato Demo has made a call, an Outbound Call of 3 min 34 s marked Completed, and below it Lerato Demo added a note Call note">
</picture> You can read your own Call Logs because the **FreePBX Agent** role has read access.

## 4. Related pages

- [Make a call from CRM](make-a-call-in-crm.md)
- [During a call](during-a-call.md)
- [After a call](after-a-call.md)
- [Set up an extension](set-up-an-extension.md)
- [API methods](../reference/api.md)
