# Calls dashboard for the manager

Date: 2026-12-01
Status: **Done** on dev, waits for push and deploy.

## Problem

The FreePBX manager cannot see at a glance how the phones are doing: who is on, how many calls came in, how many were missed and whether anyone called the missed people back. Today that means opening the **Call Log** list and counting by hand.

## Goal

- A **Calls** workspace in Desk shows, on one page: agents Available and Away now, calls today, this week and this month (incoming, outgoing, answered, missed), missed callers not yet called back, average answer and talk time, calls per agent, the busiest hours, numbers waiting to be classified, recordings, and whether the call history sync is healthy.
- Every number opens the list or report behind it.
- Only **FreePBX Manager** and **System Manager** see it.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where | One standard **Workspace**, **Calls**, module **FreePBX**, with **Number Card**s, **Dashboard Chart**s and shortcuts, shipped as JSON in the app (`freepbx/freepbx/workspace`, `number_card`, `dashboard_chart`, `report`), so a migrate creates it. The app had no workspace before, so nothing is duplicated |
| 2 | Who sees it | The workspace `roles` are **FreePBX Manager** and **System Manager**, the two roles the app already treats as managers (`MANAGER_ROLES`). No new role. Every custom card and report checks the same roles on the server |
| 3 | Call Log read for the manager | `after_migrate` gives **FreePBX Manager** read on **Call Log** (a Custom DocPerm, the way **FreePBX Agent** gets it), so a manager who is not a System Manager can open the cards' lists. `data-model.md` already says the manager sees every call |
| 4 | Plain cards first | A count that is a filter on one doctype is a **Document Type** card with a `Timespan` filter (`today`, `this week`, `this month`) on `start_time`. A number that needs logic (call back, averages, sync health) is a **Custom** card whose method lives in `freepbx.api.dashboard` and whose logic lives in `freepbx.services.call_stats` |
| 5 | Missed | An **Incoming** call whose status is **No Answer**, **Canceled** (rejected in the browser), **Busy** or **Failed**. The CDR cannot tell a caller who hung up from one who rang out, so missed and abandoned are one number |
| 6 | Not called back | A missed number (match key, last `match_digits` digits) counts until a later call with that number: any **Outgoing** call (we tried), or an answered **Incoming** call. Withheld callers are left out, because nobody can call them back. Counted per number, not per call. The window is a filter on the card (`{"days": 7}`), not code |
| 7 | Answer time | Incoming answered calls only. A call from the CDR (`cdr-…`): `end_time - start_time - duration`, the ringing before the talk. A browser call (`fpbx-…`): `start_time - creation`, because the phone moves `start_time` to the moment it was answered. A call copied from the old CRM fork has no ring time and is left out |
| 8 | Talk time | The average `duration` of **Completed** calls, both directions |
| 9 | Agents online | The app stores **Available** and **Away** (`availability` on enabled **FreePBX Telephony Agent**s, spec 006), not whether a phone is registered right now. The dashboard shows **Available** and **Away**, and the open question asks about **Offline** |
| 10 | Sync health | **Last call sync** shows how long ago `last_cdr_sync` was, or **Off** when **Sync Call History** is off. **Sync errors today** counts **Error Log**s titled `FreePBX call history sync failed …` since midnight |
| 11 | Reports | Only where a card or chart cannot do it: **Calls per Agent** (answered, missed, not called back, averages per user, with its chart), **Calls by Hour** (a group by the hour of `start_time` is not a field, so a Group By chart cannot do it) and **Missed Calls to Return** (the list behind decision 6) |

## Data

Reads **Call Log**, **FreePBX Telephony Agent**, **FreePBX Call Classification**, **FreePBX Settings** `last_cdr_sync` and `cdr_sync_enabled`, and **Error Log**. Adds one Custom DocPerm (decision 3). Adds no doctype and no field. Listed in `data-model.md`.

## Phases

### Phase 0: check the site

- What the app stores for each number on the dashboard, on `evergro.local`. Results in **Progress**.

### Phase 1: workspace with the plain cards

- Build: the **Calls** workspace, roles from decision 2, decision 3, and the Document Type cards: **Agents available**, **Agents away**, **Calls today**, **Incoming today**, **Outgoing today**, **Answered today**, **Missed today**, **Calls this week**, **Missed this week**, **Calls this month**, **Missed this month**, **Numbers to classify**, **Recordings this month**. Shortcuts to **Call Log**, **FreePBX Call Classification** and **FreePBX Telephony Agent**.
- Check automatically: each card's count through `number_card.get_result` matches calls made in the test; a **FreePBX Manager** without System Manager can read the cards; a user without either role cannot see the workspace.
- Check by hand: open `/app/calls` as Administrator and see the cards.

### Phase 2: follow-up cards

- Build: `freepbx.services.call_stats` (decisions 5 to 8), `freepbx.api.dashboard` and the Custom cards **Missed, not called back**, **Average answer time**, **Average talk time**, **Last call sync**, **Sync errors today**; the **Missed Calls to Return** report.
- Check automatically: a missed call with no later call counts, one followed by an outgoing call or an answered incoming call does not, a withheld caller does not, two missed calls from one number count once; answer time from a CDR call and a browser call; the sync card says **Off**, **Never** and a time; a user without the roles gets `PermissionError`.
- Check by hand: the card opens the report, and the report lists the same numbers.

### Phase 3: charts

- Build: **Calls per day** and **Missed calls per day** (Count, daily, last month), **Calls by status** (Group By, this month), the **Calls per Agent** and **Calls by Hour** reports and their charts.
- Check automatically: the two reports' rows and totals on made-up calls.
- Check by hand: the charts draw on `/app/calls`.

### Phase 4: docs

- Build: a guide `docs/guides/calls-dashboard.md` with light and dark screenshots, reference entries, the docs index.
- Check by hand: open each image.

## Tests

- Unit: `freepbx/tests/test_call_stats.py`, `freepbx/tests/test_dashboard.py`.
- Browser: open `/app/calls` on `evergro.local` and see every card and chart load.

## Out of scope

- A live wallboard (it refreshes when the page loads, not every few seconds).
- Queue statistics (callers waiting in a queue, abandon rate per queue). The app does not read the PBX queue log.
- A CRM-only site. The cards count **Call Log**, which only exists with ERPNext.

## Open questions

1. **Offline agents.** The app knows **Available** and **Away**, but not whether a browser or desk phone is registered right now. Showing **Online** and **Offline** needs the PBX's live registrations (AMI or ARI, a new PBX access) or each browser reporting in to Frappe. Default until answered: show **Available** and **Away** only.
2. **Missed versus abandoned.** A caller who hung up while ringing and a call that rang out both arrive as **No Answer**. Telling them apart needs the CDR `duration` of the ring, or the queue log. Default: one **Missed** number.
3. **Which number they rang.** The app does not store the DID or ring group an incoming call came in on, so the dashboard cannot split calls by line. Default: not shown.
4. **Voicemail.** A call that went to voicemail is stored as **No Answer**, with no sign a message was left. Default: counted as missed.
5. **Call back window.** Decision 6 counts missed numbers from the last 7 days. Default: 7, changed on the card's filter.
6. **Calls by status on the 1st.** The donut counts this calendar month, so it is empty on the first day of a month. Assumed, confirm: keep the calendar month, as the spec says. A rolling 30 days needs a custom chart, because a Timespan filter has no "last 30 days".

## Progress

- 2026-12-01: Spec written.
- 2026-12-01: Phase 0 on `evergro.local`. **Call Log** has `type`, `status`, `start_time`, `end_time`, `duration`, `recording_url`, `employee_user_id` and `creation`. Missed calls arrive as **No Answer** (CDR and browser), **Canceled** (rejected in the browser), **Busy** or **Failed**. A CDR call's `start_time` is when it started ringing and `end_time - start_time - duration` is the ring (5 to 23 s on real calls); a browser call's `start_time` moves to the answer, so its ring is `start_time - creation`. **FreePBX Telephony Agent** holds `availability` (2 enabled agents, both **Available**); no record says whether a phone is registered. **FreePBX Call Classification**: 1 **Open**. `last_cdr_sync` is 2026-11-30 01:01 on dev, and 5 **Error Log**s say `FreePBX call history sync failed at linkedid …` (the method field holds that title). The app had no workspace. **FreePBX Manager** had no read on **Call Log** (only System Manager, Employee and FreePBX Agent).
- 2026-12-01: Phase 1 done. **Calls** workspace with 13 Document Type cards and 3 shortcuts, roles **FreePBX Manager** and **System Manager**, and **Call Log** read for **FreePBX Manager** in `after_migrate`. Differs from plan: the workspace was hidden from a manager because the app's **Module Def** was `Freepbx` while the doctypes say `FreePBX`, and Frappe's workspace check compares module names in Python, case and all. `modules.txt` now says `FreePBX` and the patch `rename_module_def` renames the record (production has `Freepbx` too, checked read only). 5 tests in `test_dashboard.py` (the today cards on made-up calls, the recordings card, a manager reads every card, the workspace shows for a manager and not for an agent, the patch twice); the workspace test failed before the patch.
- 2026-12-01: Phase 2 done. `freepbx/services/call_stats.py` (missed, call backs, answer and talk time, a summary), `freepbx/api/dashboard.py` (five Custom cards, managers only) and the **Missed Calls to Return** report (number, the person from the last missed call, missed calls, last missed, who it rang). 14 tests in `test_call_stats.py`. Found on the way: `last_cdr_sync` is stored as `2026-11-30T01:01:48`, which `pretty_date` cannot read, and `get_single_value` reads an empty datetime as year 1, so the card reads the settings document and parses the time first. On `evergro.local`: 2 numbers not called back in 7 days, average answer 1 s and talk 22 s this week (test calls), last sync **2 days ago** (the dev scheduler has not run the sync since 2026-11-30 01:01).
- 2026-12-01: Phase 3 done. **Calls per day** and **Missed calls per day** (Count, daily, last month), **Calls by status this month** (Group By donut) and the **Calls per Agent** and **Calls by Hour** script reports with their charts (**Calls per agent**, **Busiest hours**). 4 tests in `test_call_reports.py` (hour rows, the chart, one row per agent with counts, averages and not called back, managers only). Differs from plan: (1) **Calls per Agent** with no dates (the dashboard chart) covers the last 30 days, not the calendar month, because the month is empty on the 1st; its From Date in the report also defaults to 30 days back (assumed, confirm). (2) Found a bug from Phase 1 and 2: the workspace JSON kept `modified` 12:00 while its content changed, so migrate never reloaded it and `evergro.local` showed the Phase 1 page without the sync cards. `modified` is bumped and a test now compares the site's workspace with the shipped JSON. (3) **Busiest hours** is full width, because 24 hour labels do not fit in half.
- 2026-12-01: Phase 4 done. Guide `docs/guides/calls-dashboard.md` with three light and dark screenshots, API and doctype reference entries, docs index. Browser check on `evergro.local` (a private `frappe serve` on port 8020, because the shared dev server was down): every card and chart loads as Administrator. Values on dev: 2 available, 0 away, 1 number to classify, 2 not called back, 47 calls and 16 missed this week, 1 s answer and 22 s talk, last sync 2 days ago. Seen on the way, not this app: Desk on dev loads Frappe's `website.bundle.css` (cause not traced; Raven and Wiki were being installed by another lane) and a missing `raven.bundle.js`, which break the Desk layout and dark mode; the screenshots were taken with those two web stylesheets switched off in the page.
- 2026-12-01: Tests on `test-freepbx.local`: all 23 freepbx modules pass one by one (182 tests, 3 skipped). `run-tests --app freepbx` in one go stops before any freepbx test while ERPNext makes its test records (`Duplicate entry '_Test Project'`), a test-site data problem outside this app.
- 2026-12-17: Every card opens its list (spec 061 brief item 8). **Not called back** is now a **Report** card on **Missed Calls to Return** (hidden column `waiting`, one per row, summed), so its number is the report's row count. The three average and sync cards stay **Custom**, are titled "(average, click for the calls)" or "(click for settings)" and return a route to the **Call Log** list they average or to **FreePBX Settings**. **Sync errors today** stays **Custom**, because **Error Log** is System Manager only and a Document Type card would vanish for a **FreePBX Manager** (tried and failed `test_a_manager_without_system_manager_reads_the_cards`); it now opens the **Error Log** list with the same title and today filters. Charts **Calls per agent** and **Busiest hours** stay **Report** charts (two series per agent and an hour of day are not fields a Group By can use); their reports are in **Lists and reports**. The cards are standard JSON, loaded by migrate only when `modified` is newer, so each changed card has a newer `modified` and a test compares every shipped card with the site. 8 tests in `test_dashboard_lists.py` check each Document Type card against the length of its list, the Report card against the report, and the Custom routes against their lists, on test records rolled back after each test.
