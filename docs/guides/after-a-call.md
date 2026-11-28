---
title: After a call
---
Save what came of a call when it ends, so the call history says why the call happened, not only that it did. The notes and the outcome are saved on the call's **Call Log** and show on the person's **Calls** tab.

## 1. Before you start

- You make or take the call in Desk (`/app`), as in [Make a call](make-a-call.md) or [Take a call](take-a-call.md).
- The outcome list needs ERPNext. It has **Quote requested**, **Schedule confirmed**, **Needs a call back** and **No action**. An admin adds more at **Telephony Call Type** > **New**. A new one shows after the next page load.

## 2. Save the outcome

1. Write notes during the call if you want (see [During a call](during-a-call.md)).
2. When the call ends, the phone shows **Call ended** and the length of the call, for example **Call ended · 4 min 12 s**.
3. Pick the outcome, for example **Schedule confirmed**.
4. Add to the notes if you want.
5. Click **Save and close**. The phone closes.

<picture>
  <source srcset="../images/guides/softphone-after-call-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/softphone-after-call-light.webp" alt="The dark phone card after a call with Maria Botha (test), Supplier: Lawn Pro Equipment (test), Call ended · 4 min 12 s, the round add task button, the outcome Schedule confirmed, Notes with a note about moving Thursday's cut to Friday, and a Save and close button">
</picture>

If saving fails, the phone stays open and shows **Could not save the call:** with the reason. Try again, or copy your notes somewhere safe.

The outcome is not required. Closing the phone with the cross keeps the call and your notes with no outcome. A call that was not answered (missed, declined, cancelled or busy) has no after-call screen: the phone shows the result for three seconds and closes.

## 3. What is saved

| On the **Call Log** | What it holds |
| :--- | :--- |
| **Summary** (`summary`) | Your notes, as you last typed them |
| **Type Of Call** (`type_of_call`) | The outcome, a **Telephony Call Type** |

The outcome shows on the right of the call's row on the [**Calls** tab](calls-tab.md). Only you, as the user on the call, or a **FreePBX Manager** can save them.

## 4. Related pages

- [During a call](during-a-call.md)
- [Make a call](make-a-call.md)
- [Take a call](take-a-call.md)
- [Calls tab](calls-tab.md)
- [API methods](../reference/api.md)
