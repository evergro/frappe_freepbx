---
title: During a call
---
The buttons on the phone while you talk: mute yourself, put the caller on hold, press menu digits, write notes and add a task. They work the same on a call you made and a call you took.

## 1. Before you start

- You are on a call in Desk (`/app`), as in [Make a call](make-a-call.md) or [Take a call](take-a-call.md). The buttons show once the other side answers.

## 2. The buttons

The round buttons under the timer, from left to right:

| Button | What it does |
| :--- | :--- |
| Microphone | Mutes you, so the caller hears nothing. Click again to unmute. It turns red while you are muted |
| Pause | Puts the caller on hold. They hear the PBX's music and you hear nothing. The top of the phone turns amber and shows **On hold**, and the button becomes a play button. Click it to go back to the caller |
| Dots | Opens the keypad. Each key sends that digit, for example to pick an option in a menu (**Press 1 for sales**), and plays the key's tone so you hear it went through. While the keypad is open you can also type the digits, `*` and `#` on your computer's keyboard, unless you are typing in **Notes** or another box. Click the button again to close the keypad |
| Phone with an arrow | Transfers the caller (see [Transfer a call](transfer-a-call.md)) |
| Clipboard | Opens the form to add a task for yourself (see section 4) |
| Red phone | Hangs up |

<picture>
  <source srcset="../images/guides/softphone-on-hold-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-on-hold-light.webp" alt="The phone card with an amber top showing Maria Botha (test), Supplier: Lawn Pro Equipment (test), 0715550187 and On hold, an amber play button among the round mute, keypad, add task and hang up buttons, the keypad with keys 1 to 9, star, 0 and hash, and Notes with a note about moving Thursday's cut to Friday">
</picture>

The keypad, the transfer list and the task form open in the same place under the buttons, so only one is open at a time: opening one closes the other.

If the PBX does not accept the hold, the phone stays on the call and shows **Could not put the caller on hold:** with the reason, and you can try again. If the phone has lost its connection to the PBX (your internet dropped, or the PBX restarted), it shows **The phone has lost its connection to the PBX, so the caller cannot be put on hold. It is reconnecting.** The call's audio may still work, because it does not go through that connection. If a digit cannot be sent, it shows **Could not send the tone.**

While on hold you stay muted if you were muted before, and you stay on hold if you click the microphone.

## 3. Write notes

1. Type in the **Notes** box under the buttons.
2. The notes are saved on the call's **Call Log** two seconds after you stop typing, so a closed tab loses at most the last two seconds of typing.

When the call ends you can add to them and pick the outcome (see [After a call](after-a-call.md)).

## 4. Add a task

Make a follow-up task for yourself without leaving the call, for example to send a quote.

1. Click the clipboard button next to the red hang up button. After the call it is the button under **Call ended**, so you can still add a task before **Save and close**.
2. Type what needs doing, for example **Send the quote for the back lawn**.
3. Pick a due date if there is one. Click **Due date** and choose a day in the calendar, the same calendar as every date field in Desk. It opens above the field.
4. Click **Add task**. A message **Task added to** and the person's name shows, for example **Task added to Lawn Pro Equipment (test)**.

<picture>
  <source srcset="../images/guides/softphone-add-task-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-add-task-light.webp" alt="The phone card on a call with Maria Botha (test) and the task form open: Desk's calendar for December 2026 above the Due date field with 1 December picked, the field showing 01-12-2026, and Cancel and Add task buttons">
</picture>

The task is a **ToDo** assigned to you. It shows in your **ToDo** list and on the record it is linked to: the Customer, Supplier or Lead the caller belongs to, else their Contact. When nobody in Frappe has the number, the task is linked to the call's **Call Log** and the message says only **Task added**.

> **Note:** On a site without ERPNext the task is a CRM **CRM Task** instead, and you need the **Sales User** role to add one.

## 5. Related pages

- [Transfer a call](transfer-a-call.md)
- [After a call](after-a-call.md)
- [Make a call](make-a-call.md)
- [Take a call](take-a-call.md)
