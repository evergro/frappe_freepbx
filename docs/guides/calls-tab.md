---
title: See a person's calls
---
Every **Customer**, **Supplier**, **Lead** and **Contact** in Desk has a **Calls** tab with every call to and from them. It needs ERPNext.

## 1. Open the tab

1. Open the Customer, Supplier, Lead or Contact.
2. Click the **Calls** tab, the last tab on the form. The address ends in `#calls`, so a refresh or a shared link opens the same tab.

<picture>
  <source srcset="../images/guides/calls-tab-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/calls-tab-light.webp" alt="The Calls tab of the demo supplier Greenfield Supplies with a red Missed call and a blue Outgoing call of 1 min 3 s, each with the number 0715550187, the staff member Lerato Demo, the date and time, and a Call back button">
</picture>

## 2. Read a row

| Part | Means |
| :--- | :--- |
| Green arrow down | An incoming call that was answered |
| Blue arrow up | An outgoing call |
| Red arrow, **Missed** | An incoming call nobody answered |
| **Incoming · 4 min 12 s** | The direction and the talk time. An outgoing call that was not answered shows its status, for example **Outgoing · No Answer** |
| The number under it | The other person's number |
| The name and time | The staff member on the call, and when it started, in your own time zone. If the time looks hours out, check **Time Zone** in **My Settings** |
| Right side | The call's outcome, once spec 004 lets you pick one |

A Customer, Supplier or Lead also shows the calls of its Contacts. The newest call is first. **Load more** shows the next 20.

A call logged in Frappe CRM shows here too, when CRM is installed on the same site. It is copied to a **Call Log** with the same id and linked by number, and a deal's call also links the Customer that CRM made for the deal. A note written on the call in CRM becomes the call's notes here.

<picture>
  <source srcset="../images/guides/calls-tab-crm-call-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/calls-tab-crm-call-light.webp" alt="The Calls tab of the demo customer Hillcrest Gardens with one Outgoing call of 1 min 35 s to 0215550177 by Lerato Demo, a call that was logged in Frappe CRM">
</picture>

## 3. Call back

Click **Call back** on a row, then **Call**. The phone opens as in [Make a call](make-a-call.md). The button shows only when you have an extension.

## 4. Who sees calls

Everyone who can open the record sees all its calls. Recordings (spec 009) stay limited to the users on the call and **FreePBX Manager**.

## 5. Related pages

- [Make a call](make-a-call.md)
- [Take a call](take-a-call.md)
