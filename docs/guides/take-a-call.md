---
title: Take a call in Desk
---
Answer a call to your extension in ERPNext Desk (`/app`). You need a **FreePBX Telephony Agent** record with **Enabled** ticked (see [Set up an extension](set-up-an-extension.md)).

## 1. Before you start

- Keep `/app` open in a tab. Only one tab holds the phone and rings, so your extension registers once.
- Allow the microphone when the browser asks.
- Be **Available** in the [phone panel](phone-panel.md). When you are **Away**, FreePBX does not ring you, in the browser or on your desk phone.

## 2. Answer or decline

1. When someone calls your extension, the phone opens at the bottom right with the caller and **Incoming call...**, and the browser rings.
2. Click **Accept** to talk, or **Reject** to send the caller away.
3. After **Accept**, the phone shows a timer, the mute, hold, keypad and red hang up buttons, and a box for notes (see [During a call](during-a-call.md)).

<picture>
  <source srcset="../images/guides/softphone-incoming-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-incoming-light.webp" alt="The dark phone card with a pulsing avatar, Sales: Maria Botha (test), Supplier: Lawn Pro Equipment (test), 0715550187, Incoming call..., and Accept and Reject buttons">
</picture>

The caller line keeps the name the PBX sends before a colon, such as **Sales:** for a ring group, and puts the person's name after it. Under it is the Customer, Supplier or Lead they belong to, with its ID, for example **Supplier: Lawn Pro Equipment**, so you know who is calling and from where. When nobody in Frappe has the number, it shows the number.

If you are already on a call, a second caller hears busy.

## 3. More than one tab

The first Desk tab you open holds the phone. Other tabs show a small bar, **Phone is open in another tab**. Click **Use here** to move the phone to that tab. When you close the tab that holds the phone, another open tab takes it over.

<picture>
  <source srcset="../images/guides/softphone-other-tab-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-other-tab-light.webp" alt="A small dark bar at the bottom right of Desk saying Phone is open in another tab, with a green Use here button">
</picture>

The lock covers `/crm` too: a Desk tab and a CRM tab share one phone.

## 4. In CRM

Open `/crm` the way you always do. The same phone starts there for a user with an extension, and an incoming call shows the same card with **Accept** and **Reject**, in CRM's light and dark themes alike.

<picture>
  <source srcset="../images/guides/crm-softphone-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/crm-softphone-light.webp" alt="The Leads list in Frappe CRM at /crm, with the dark phone card at the bottom right showing Sales: 0825550142, Incoming call..., and green Accept and red Reject buttons">
</picture>

Messages from the phone, such as **Task added**, show at the top right of `/crm`, because CRM has no Desk alerts. CRM's own **Make a Call** buttons call through this phone too (see [Make a call from CRM](make-a-call-in-crm.md)).

## 5. What is saved

The **Call Log** starts as **Ringing**. **Accept** makes it **In Progress**, then **Completed** with the talk time. **Reject** saves **Canceled**. A call nobody answers before the PBX stops ringing saves **No Answer**. The call is linked to the person who has the number, as in [Make a call](make-a-call.md).

## 6. Related pages

- [During a call](during-a-call.md)
- [After a call](after-a-call.md)
- [Make a call](make-a-call.md)
- [Set up an extension](set-up-an-extension.md)
