---
title: Transfer a call
---
Pass a caller on to a colleague or a ring group from the browser phone, so they do not have to phone back on another number.

## 1. Before you start

- You are on a call in Desk (`/app`), as in [Make a call](make-a-call.md) or [Take a call](take-a-call.md).
- Colleagues show in the list when they have an enabled **FreePBX Telephony Agent** (see [Set up an extension](set-up-an-extension.md)).
- Ring groups and queues show when an admin has added them to **FreePBX Settings** (section 4).

## 2. Blind transfer

Blind sends the caller straight over and you drop off. Use it when you know the person or group can take the call.

1. Click the transfer button (the phone with an arrow) among the round buttons.
2. Leave **Blind** picked.
3. Click a ring group, for example **Sales queue**, or a colleague. A colleague's row shows their extension and **Available**, **Away** or **On a call**.
4. The phone shows **Transferring to …** while the PBX moves the caller, then the after-call screen.

<picture>
  <source srcset="../images/guides/softphone-transfer-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-transfer-light.webp" alt="The phone card on a call with Maria Botha (test), the transfer button pressed, Blind picked next to a greyed out Attended, and the targets Sales queue (test) Ring group, Sipho Dlamini (test) Ext 302 Available, and Lerato Mokoena (test) Ext 303 On a call">
</picture>

If the PBX refuses the transfer, the phone stays on the call and shows **Could not transfer the call:** with the reason. If the target cannot be reached, it shows **The transfer did not go through** with the SIP code, and the caller is still with you.

**Away** and **On a call** come from Frappe, not the PBX: **On a call** means that colleague has a call in **In Progress** now. You can still transfer to them.

## 3. What is saved

Your **Call Log** ends as **Completed** with your talk time, and **Transferred to** and the target is added to its notes. You can still add to the notes and pick the outcome on the after-call screen (see [After a call](after-a-call.md)). The colleague's part of the call is a separate **Call Log**.

## 4. Add ring groups (admin)

1. Open **FreePBX Settings** (`/app/freepbx-settings`). You need **System Manager**.
2. In **Transfer** > **Transfer Targets**, click **Add Row**.
3. Type the **Label** staff see, for example **Sales queue**, and the ring group or queue **Number** from FreePBX, for example `600`.
4. Click **Save**. Staff see it the next time they open **Transfer**.

<picture>
  <source srcset="../images/guides/settings-transfer-targets-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/settings-transfer-targets-light.webp" alt="The Transfer section of FreePBX Settings with a Transfer Targets table holding one row, Sales queue (test) with number 600, and an Add Row button">
</picture>

A number with anything other than digits, `*` and `#` fails with **Transfer target …: the number may contain only digits, * and #.**

## 5. Related pages

- [During a call](during-a-call.md)
- [After a call](after-a-call.md)
- [Doctypes and fields](../reference/doctypes.md)
