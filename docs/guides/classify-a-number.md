---
title: Classify an unknown number
---
When a call's number is on no Customer, Supplier, Lead or Contact, the app asks the user on the call to say who it was. That way every caller ends up on a record, and staff don't lose track of who called.

## 1. When you are asked

- After a call with a number that matches nobody, the phone shows **Classify this number** on the after-call screen.
- You also get a **ToDo**: **Classify this number: 0715550163**. It is in your **ToDo** list and notifications, and opens the number's **FreePBX Call Classification**.
- You are asked once per number. Ten calls from the same number make one question, and every one of those calls is linked to it.
- A withheld number, or an extension, is never asked about.

<picture>
  <source srcset="../images/guides/softphone-classify-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-classify-light.webp" alt="The phone after a 1 min 14 s call from 0715550163, with a box titled Classify this number that says 0715550163 is not on any record yet and a Disregard button, above the outcome, notes and Save and close">
</picture>

## 2. Disregard a number

For a wrong number, or a sales call to us:

1. On the after-call screen, click **Disregard**. Or open the **ToDo** and click **Disregard** on the form, then **Yes**.
2. The number is marked **Disregarded** and the **ToDo** is closed.

You are never asked about that number again. Its calls stay logged to you, with no person linked.

## 3. Who is asked

| The call | Who gets the question |
| :--- | :--- |
| Made or taken in the browser | The user on the call |

Only that user and a **FreePBX Manager** can see and answer a number's classification.

## 4. Related pages

- [After a call](after-a-call.md)
- [Sync call history](call-history.md)
- [Doctypes and fields](../reference/doctypes.md)
