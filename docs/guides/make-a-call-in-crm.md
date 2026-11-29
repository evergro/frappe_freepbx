---
title: Make a call from CRM
---
Call a lead or a deal from Frappe CRM (`/crm`) with CRM's own **Make a Call** buttons. They use the same browser phone as Desk, so you need a **FreePBX Telephony Agent** record with **Enabled** ticked (see [Set up an extension](set-up-an-extension.md)).

## 1. Before you start

- Open `/crm`. The phone registers your extension when the page loads, and the console shows **FreePBX: Ready to make and receive calls!**
- This app turns CRM's call buttons on only for users with an enabled extension, so the click always has a phone to go to.

## 2. Call a lead or deal

1. Click the phone icon under the name of a lead or deal (tooltip **Make a Call**), or **Make a Call** in the menu of a lead card in the **Kanban** view. On a deal, CRM calls the mobile number of the primary contact.
2. Click **Call** in CRM's **Call \*43?** dialog, or **Cancel** to stop. The question follows **Confirm Before Calling** in **FreePBX Settings**, the same as in Desk.

<picture>
  <source srcset="../images/guides/crm-call-confirm-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/crm-call-confirm-light.webp" alt="CRM's dialog Call *43? over the lead Sipho Dlamini (test), with Cancel and a solid Call button">
</picture>

3. The phone opens at the bottom right with the person's name, the CRM Lead or CRM Deal they belong to (for example **CRM Lead: CRM-LEAD-2026-00014**), and the number. Everything during and after the call works as in Desk (see [During a call](during-a-call.md)).

<picture>
  <source srcset="../images/guides/crm-call-button-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/crm-call-button-light.webp" alt="The CRM lead Sipho Dlamini (test) in /crm with the dark phone card on a call: Sipho Dlamini (test), CRM Lead: CRM-LEAD-2026-00014, *43, a timer at 00:04, round mute, hold, keypad, transfer, add task and red hang up buttons, and a Notes box">
</picture>

The list view's phone icon next to **Mobile No.** is only a label in CRM. It does not call. To call any number, use the dial pad in the [phone panel](phone-panel.md#6-in-crm) at the right of CRM's top header.

## 3. What is saved

With ERPNext installed, the call is an ERPNext **Call Log**, copied to a **CRM Call Log** on the lead or deal (see [Make a call from Desk](make-a-call.md)). On a site with CRM only, the call is a **CRM Call Log** that points at the CRM Lead or CRM Deal with that number, found the way CRM's own Twilio integration finds it. Either way the call shows on the lead's or deal's **Activity** tab once it ends.

> **Note:** If a CRM upgrade moves the code behind the **Make a Call** buttons, they stop reaching the phone, and the browser console shows **FreePBX: CRM call buttons not found, CRM version** and the version. Incoming calls still ring. The Playwright test `tests/e2e/crm-softphone.spec.js` catches this before an upgrade reaches staff.

## 4. Related pages

- [Make a call from Desk](make-a-call.md)
- [Take a call](take-a-call.md)
- [During a call](during-a-call.md)
- [After a call](after-a-call.md)
