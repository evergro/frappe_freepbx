---
title: Calls dashboard
---
The **Calls** dashboard shows the manager, on one page, how the phones are doing: who is available, how many calls came in and went out, which callers were missed and not called back, how long callers wait and talk, who took the calls, the busiest hours and whether the call history sync is running.

To find it: **Calls** in the Desk sidebar (`/app/calls`). Only users with the **FreePBX Manager** or **System Manager** role see it. Anyone else gets no **Calls** entry in the sidebar, and a report from it says **Only a FreePBX Manager can see the Calls dashboard.**

## 1. Before you start

- Give the manager the **FreePBX Manager** role: **User** > **Roles**. The role also lets them open every **Call Log**.
- Turn on **Sync Call History** in **FreePBX Settings** ([Sync call history](call-history.md)). Without it, only calls made in the browser are counted, and **Minutes since last call sync** stays 0.

## 2. What the cards show

Every card opens the list or report that holds exactly the records it counts, so the number on the card and the rows you see are the same. Click a card to open it.

Most cards are plain counts of a list. Three cards show an average or a time, which a list cannot give, so their title says so and they open the calls or settings they come from:

- **Average answer time this week** (in seconds) opens the answered incoming calls of this week.
- **Average talk time this week** (in seconds) opens the answered calls of this week.
- **Minutes since last call sync** opens **FreePBX Settings**.

**Sync errors today** opens the **Error Log** list when you can read it. **Not called back** opens the **Missed Calls to Return** report, and its number is the number of rows in that report.

| Section | Card | What it counts |
| :--- | :--- | :--- |
| **Now** | **Agents available**, **Agents away** | Enabled **FreePBX Telephony Agent**s by their **Available** or **Away** status from the [phone panel](phone-panel.md) |
| | **Numbers to classify** | **FreePBX Call Classification**s still **Open** ([Classify an unknown number](classify-a-number.md)) |
| | **Not called back** | Numbers that missed us in the last 7 days and that nobody has called since, and that have not called again and been answered. One number counts once, however often it called. Withheld callers are left out |
| **Today** | **Calls today**, **Incoming today**, **Outgoing today**, **Answered today**, **Missed today** | Calls that started today. **Answered** is status **Completed**. **Missed** is an incoming call with status **No Answer**, **Canceled**, **Busy** or **Failed** |
| **This week and month** | **Calls this week**, **Missed this week**, **Calls this month**, **Missed this month** | The same counts for this week and this month |
| | **Recordings this month** | Calls this month with a recording |
| | **Average answer time this week** | How long an answered incoming call rang before someone picked up, in seconds |
| | **Average talk time this week** | The average length of answered calls, both directions, in seconds |
| **Call history sync** | **Minutes since last call sync** | Whole minutes since the sync last ran, 0 when it is off or has never run |
| | **Sync errors today** | **Error Log**s from the sync since midnight. More than zero means some calls did not arrive |
| **AI receptionist** | **AI calls this month** | Calls the AI answered since the first of the month |
| | **AI spend this month (USD)** | What those calls cost, from the tokens OpenAI reports. Compare it with the cap on **AI Receptionist Settings** |

<picture>
  <source srcset="../images/guides/calls-dashboard-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/calls-dashboard-light.webp" alt="The Calls workspace in Desk with the cards under Now: Agents available 2, Agents away 0, Numbers to classify 1, Not called back 2; under Today five cards at 0; under This week and month: Calls this week 47, Missed this week 16, Calls this month 0, Missed this month 0, Recordings this month 0, Average answer time this week 1s, Average talk time this week 22s">
</picture>

> **Note:** A caller who hung up while it rang and a call that rang out both arrive from FreePBX as **No Answer**, so the dashboard counts them as one **Missed** number. A call that went to voicemail is counted as missed too.

## 3. The charts

| Chart | Shows |
| :--- | :--- |
| **Calls per day**, **Missed calls per day** | One bar per day for the last month |
| **Calls by status this month** | A donut of this month's calls by status |
| **Calls per agent** | Answered and missed calls for each staff member over the last 30 days, from the **Calls per Agent** report |
| **Busiest hours** | Incoming and outgoing calls by the hour they started, over the last 30 days, from the **Calls by Hour** report |

<picture>
  <source srcset="../images/guides/calls-dashboard-charts-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/calls-dashboard-charts-light.webp" alt="The Charts section with two bar charts, Calls per day and Missed calls per day, for 1 to 30 November 2026, set to Last Month and Daily, with the busiest days near the end of the month">
</picture>

<picture>
  <source srcset="../images/guides/calls-dashboard-agents-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/calls-dashboard-agents-light.webp" alt="Calls by status this month showing No Data on the 1st of the month, Calls per agent with answered and missed bars for Ntando Mazibuko, Administrator and Lerato Demo, Busiest hours with incoming and outgoing bars for the hours 00 to 23, and the Lists and reports links Call Log, Agents, Numbers to classify, Missed Calls to Return, Calls per Agent and Calls by Hour">
</picture>

> **Note:** **Calls by status this month** and the **this month** cards count from the 1st, so they are empty on the first day of a month.

## 4. The reports

Open them from **Lists and reports** at the bottom of the page. Change **From Date** and **To Date** to look at another period.

| Report | One row per | Columns |
| :--- | :--- | :--- |
| **Missed Calls to Return** | Number that missed us and was not called back | The number, who it is, how many missed calls, the last one and who it rang |
| **Calls per Agent** | Staff member on the calls | Extension, **Available** or **Away** now, calls, incoming, outgoing, answered, missed, not called back, average answer, average talk, total talk time, recordings. Calls on no staff member show as **Nobody** |
| **Calls by Hour** | Hour of the day, 00:00 to 23:00 | Calls, incoming, outgoing, answered, missed |

## 5. What it cannot show yet

- Whether a phone is switched on and registered right now. **Available** and **Away** are what the user picked, not whether their browser or desk phone is connected (spec 012, open question 1).
- Which business number a caller dialled, and queue statistics such as callers waiting.
- The page does not refresh by itself. Reload it to see new calls.

## 6. Related pages

- [Sync call history](call-history.md)
- [Classify an unknown number](classify-a-number.md)
- [Use the phone panel](phone-panel.md)
- [Doctypes and fields](../reference/doctypes.md)
