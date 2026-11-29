---
title: Classify an unknown number
---
When a call's number is on no Customer, Supplier, Lead or Contact, the app asks the user on the call to say who it was. That way every caller ends up on a record, and staff don't lose track of who called.

## 1. When you are asked

- After a call with a number that matches nobody, the phone shows **Classify this number** on the after-call screen.
- A call from a desk phone is asked about after the next call history sync, by **ToDo** only.
- You also get a **ToDo**: **Classify this number: 0715550163**. It is in your **ToDo** list and notifications, and opens the number's **FreePBX Call Classification**.
- You are asked once per number. Ten calls from the same number make one question, and every one of those calls is linked to it.
- A withheld number, or an extension, is never asked about.

<picture>
  <source srcset="../images/guides/softphone-classify-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-classify-light.webp" alt="The phone after a 1 min 35 s call from 0715550169, with a box titled Classify this number that says 0715550169 is not on any record yet, and the buttons Lead, Customer, Supplier and Disregard, above the outcome, notes and Save and close">
</picture>

## 2. Make a Lead, Customer or Supplier

### Before you start

- You need the right to create that record in ERPNext: **Sales User** for a Lead or Customer, **Purchase Master Manager** for a Supplier. Without it you get **Not permitted** and nothing changes.
- A new Customer goes in the **Default Customer Group** of **Selling Settings**. It must not be a group such as **All Customer Groups**, or you get **Set a Default Customer Group that is not a group in Selling Settings**.

### On the after-call screen

1. Click **Lead**, **Customer** or **Supplier**.
2. Type the name. For a Customer or Supplier, records with that name show below the box: click **Add to …** to put the number on that record instead of making a new one.
3. Click **Make Lead** (or **Make Customer**, **Make Supplier**).

### From the ToDo

1. Open the **ToDo** **Classify this number: …**. It opens the number's **FreePBX Call Classification**.
2. Click **Classify**, then **Lead**, **Customer** or **Supplier**.
3. For a Customer or Supplier, pick one in **Existing Customer** (or **Existing Supplier**) to add the number to it, or leave it empty and type the new name. For a Lead, type their name.
4. Click **Save**.

<picture>
  <source srcset="../images/guides/classification-dialog-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/classification-dialog-light.webp" alt="The FreePBX Call Classification for 0715550169 with the dialog Supplier for 0715550169 open, its Existing Supplier field listing the demo suppliers Greenfield Supplies, Irrigation Direct and Lawn Pro Equipment">
</picture>

### What happens

| You picked | The app |
| :--- | :--- |
| **Lead** | Makes a Lead with the number as its mobile number, owned by you |
| A new **Customer** or **Supplier** | Makes it, and ERPNext makes its primary Contact with the number |
| An existing **Customer** or **Supplier** | Adds the number to its primary Contact, or makes that Contact if it has none |

Then every call from the number, however it was written, is linked to the record (and its Contact), so they show on its **Calls** tab and timeline. The question is marked **Classified** and the **ToDo** is closed. Later calls from the number match the record, so nobody is asked again. Nothing is unlinked.

## 3. Disregard a number

For a wrong number, or a sales call to us:

1. On the after-call screen, click **Disregard**. Or open the **ToDo** and click **Disregard** on the form, then **Yes**.
2. The number is marked **Disregarded** and the **ToDo** is closed.

You are never asked about that number again. Its calls stay logged to you, with no person linked.

## 4. Who is asked

| The call | Who gets the question |
| :--- | :--- |
| Made or taken in the browser | The user on the call, when the call ends |
| Made or taken on a desk phone or another softphone | The extension's user, after the next [call history sync](call-history.md) (within 5 minutes) |
| On an extension that no **FreePBX Telephony Agent** owns | The **Fallback User** in **FreePBX Settings** (Administrator by default) |

Only that user and a **FreePBX Manager** can see and answer a number's classification.

## 5. Related pages

- [After a call](after-a-call.md)
- [Sync call history](call-history.md)
- [Doctypes and fields](../reference/doctypes.md)
