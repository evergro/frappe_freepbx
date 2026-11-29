---
title: Use the phone panel
---
The phone panel shows whether your phone is connected, lets you set yourself **Away** so calls stop ringing, lets you call any number with a dial pad, and lists your last five calls. Open it from the phone icon in the Desk navbar, next to the notifications bell, on any page under `/app`. In Frappe CRM (`/crm`) the same icon sits at the right of the top header, after the page's own buttons (see [In CRM](#6-in-crm)).

## 1. Before you start

- You need a **FreePBX Telephony Agent** record with **Enabled** ticked (see [Set up an extension](set-up-an-extension.md)). Users without one do not see the phone icon.
- Open `/app` in one tab. The phone connects in the first tab you open.

## 2. Check that your phone is connected

The dot on the phone icon shows the state of your phone:

| Dot | Means |
| :--- | :--- |
| Green | Your extension is registered with FreePBX and you are **Available** |
| Amber | Your extension is registered and you are **Away** |
| Grey | Your phone is not connected, or it is open in another tab |

Click the phone icon. The top of the panel shows your extension and your availability, for example **Ext 305 · Available**, or **Not connected**, or **Phone is open in another tab**.

## 3. Set yourself Away or Available

1. Click the phone icon.
2. Click **Away** when you do not want calls, or **Available** when you do.

The panel shows **Telling the PBX...** for a few seconds while the phone dials the Do Not Disturb code (`*78` for **Away**, `*79` for **Available**, set in **FreePBX Settings**). Then the dot turns amber or green. **Away** is FreePBX Do Not Disturb, so neither the browser nor the desk phone on your extension rings. The buttons are off while the phone is not connected or you are on a call.

If the PBX does not take the code, you see **Could not set Away: ...** and your status stays as it was.

If you turn DND on or off somewhere else, for example `*78` or `*79` on your desk phone, the dot follows within a few seconds and **Availability** on your **FreePBX Telephony Agent** is saved. The phone watches your extension's DND hint on the PBX (`*76` and your extension, for example `*76305`).

**Away** stays on when you close the browser, because it lives on the PBX. You are made **Available** again the next time you log in, and the first time your phone connects each day, so you never stay **Away** all week by mistake.

## 4. Call a number

1. Click the phone icon.
2. Type the number or extension, or click it on the dial pad.
3. Press **Enter** or click **Call**.

The panel closes and the call starts in the phone at the bottom right, the same way as a call from a record (see [Make a call](make-a-call.md)). A number like `+27 82 555 0142` is dialed as `0825550142`, using the dialing rules in **FreePBX Settings**. **Call** is off while the phone is not connected or you are already on a call.

<picture>
  <source srcset="../images/guides/phone-panel-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/phone-panel-light.webp" alt="The Phone panel open under the navbar phone icon with an amber dot, showing Ext 9399 · Away, Away picked in the Available and Away switch, an empty number box, a dial pad, a Call button, and Recent calls: Thabo Nkosi (test) 9 minutes ago with No outcome, Maria Botha (test) Missed, and two older outgoing calls">
</picture>

## 5. Your recent calls

**Recent calls** lists your last five calls, newest first. Each row shows the person's name, or the number when nobody has that number, and when the call was. A green arrow is a call you answered, a red one is a missed call, and an arrow pointing up and right is a call you made.

- **No outcome** marks an answered call that was closed without an outcome. Click the row to open its **Call Log**, then set **Type Of Call**.
- Click the phone icon at the end of a row to call that number again.

The list is read again each time you open the panel, and when a call ends while it is open.

## 6. In CRM

The panel in `/crm` works the same way and follows CRM's light and dark theme. **Away** and **Available** are the same setting as in Desk, so switching in one shows in the other.

<picture>
  <source srcset="../images/guides/crm-phone-panel-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/crm-phone-panel-light.webp" alt="The CRM lead Sipho Dlamini (test) in /crm with the Phone panel open under the phone icon at the right of the top header: Ext 305 · Available, Available picked, an empty number box, a dial pad, a black Call button, and Recent calls with two outgoing calls to Gomolemo at 09:42 AM and 09:15 AM">
</picture>

Clicking a recent call opens CRM's **Call Logs** page, because CRM has no page for a single call log.

## 7. Related pages

- [Make a call from CRM](make-a-call-in-crm.md)

- [Make a call](make-a-call.md)
- [After a call](after-a-call.md)
- [Take a call](take-a-call.md)
- [API methods](../reference/api.md#set_availability)
