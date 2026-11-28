---
title: Take a call in Desk
---
Answer a call to your extension in ERPNext Desk (`/app`). You need a **FreePBX Telephony Agent** record with **Enabled** ticked (see [Set up an extension](set-up-an-extension.md)).

## 1. Before you start

- Keep `/app` open in a tab. Only one tab holds the phone and rings, so your extension registers once.
- Allow the microphone when the browser asks.

## 2. Answer or decline

1. When someone calls your extension, the card opens at the bottom right with **Incoming call** and the caller, and the browser rings.
2. Click **Answer** to talk, or **Decline** to send the caller away.
3. After **Answer**, the card shows **On call** and a timer. Click **Hang up** to end the call.

<picture>
  <source srcset="../images/guides/softphone-incoming-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-incoming-light.webp" alt="The softphone card showing Incoming call from Sales: Thabo Nkosi (demo), the line Matched Thabo Nkosi (demo) on the last 9 digits of 0825559871, and Decline and Answer buttons">
</picture>

The caller line keeps the name the PBX sends before a colon, such as **Sales:** for a ring group, and puts the matched person's name after it. When nobody in Frappe has the number, it shows the number.

If you are already on a call, a second caller hears busy.

## 3. More than one tab

The first Desk tab you open holds the phone. Other tabs show **Phone is open in another tab**. Click **Use here** to move the phone to that tab. When you close the tab that holds the phone, another open tab takes it over.

<picture>
  <source srcset="../images/guides/softphone-other-tab-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-other-tab-light.webp" alt="A small card at the bottom right of Desk saying Phone is open in another tab, with a Use here button">
</picture>

> **Note:** Our CRM fork's phone on `/crm` does not know about this lock until spec 008. If `/crm` and `/app` are both open, both register your extension.

## 4. What is saved

The **Call Log** starts as **Ringing**. **Answer** makes it **In Progress**, then **Completed** with the talk time. **Decline** saves **Canceled**. A call nobody answers before the PBX stops ringing saves **No Answer**. The call is linked to the person who has the number, as in [Make a call](make-a-call.md).

## 5. Related pages

- [Make a call](make-a-call.md)
- [Set up an extension](set-up-an-extension.md)
