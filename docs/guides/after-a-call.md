---
title: After a call
---
Write notes during a call and save what came of it when the call ends, so the call history says why the call happened, not only that it did. The notes and the outcome are saved on the call's **Call Log** and show on the person's **Calls** tab.

## 1. Before you start

- You make or take the call in Desk (`/app`), as in [Make a call](make-a-call.md) or [Take a call](take-a-call.md).
- The outcome list needs ERPNext. It has **Quote requested**, **Schedule confirmed**, **Needs a call back** and **No action**. An admin adds more at **Telephony Call Type** > **New**. A new one shows after the next page load.

## 2. Write notes during the call

1. When the call connects, a box **Notes for this call** shows under the buttons.
2. Type your notes. They are saved two seconds after you stop typing, so a closed tab loses at most the last two seconds of typing.

## 3. Save the outcome

1. When the call ends, the phone shows **Call ended** and the length of the call, for example **Call ended · 4 min 12 s**.
2. Pick the outcome, for example **Schedule confirmed**.
3. Add to the notes if you want.
4. Click **Save and close**. The phone closes.

<picture>
  <source srcset="../images/guides/softphone-after-call-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-after-call-light.webp" alt="The dark phone card after a call with Maria Botha (test), Supplier: Lawn Pro Equipment (test), Call ended · 4 min 12 s, the outcome Schedule confirmed, a note about moving Thursday's cut to Friday morning, and a Save and close button">
</picture>

If saving fails, the phone stays open and shows **Could not save the call:** with the reason. Try again, or copy your notes somewhere safe.

The outcome is not required. Closing the phone with the cross keeps the call and your notes with no outcome. A call that was not answered (missed, declined, cancelled or busy) has no after-call screen: the phone shows the result for three seconds and closes.

## 4. What is saved

| On the **Call Log** | What it holds |
| :--- | :--- |
| **Summary** (`summary`) | Your notes, as you last typed them |
| **Type Of Call** (`type_of_call`) | The outcome, a **Telephony Call Type** |

The outcome shows on the right of the call's row on the [**Calls** tab](calls-tab.md). Only you, as the user on the call, or a **FreePBX Manager** can save them.

## 5. Related pages

- [Make a call](make-a-call.md)
- [Take a call](take-a-call.md)
- [Calls tab](calls-tab.md)
- [API methods](../reference/api.md)
