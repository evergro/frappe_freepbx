# Phone panel and availability

Date: 2026-11-28
Status: **Draft.**

## Problem

Staff cannot tell whether their phone is connected, cannot stop calls ringing while they are busy with something else, and cannot dial a number that is not on a record.

## Goal

- A phone icon in the Desk navbar shows a green dot when registered and **Available**, amber when **Away**, and grey when not connected.
- Clicking it opens the **Phone** panel: **Available** and **Away**, a dial pad to call any number, and the last five calls with **No outcome** marked.
- **Away** users are not rung.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Away is DND | **Away** is FreePBX Do Not Disturb, and the user turns it on and off from Frappe (decided 2026-11-28). Picking **Away** dials `dnd_on_code` (`*76`), picking **Available** dials `dnd_off_code` (`*77`), so a desk phone on the same extension stops ringing too |
| 1a | DND set outside Frappe | When DND is turned on or off on a desk phone, Frappe follows. The browser subscribes to the extension's DND hint on the PBX (SIP SUBSCRIBE, FreePBX "DND hints"), so the dot changes within seconds. If Phase 0 finds the hint is not available, the CDR sync (009) reads `*76` and `*77` calls from that extension instead, within 5 minutes |
| 1b | Closing and logging in | **Away** stays on when the tab or browser is closed, because DND lives on the PBX. A new Frappe login, and the first time the softphone connects each day, set the user back to **Available** (decided 2026-11-28), so someone who stays logged in all week does not stay **Away**. An `on_login` hook clears `availability_reset_on` on **FreePBX Telephony Agent**. `get_sip_config` answers `reset_availability: true` when `availability_reset_on` is not today, and sets it to today. The softphone then dials `dnd_off_code` once it registers |
| 2 | Where it is stored | `availability` on **FreePBX Telephony Agent**, written only from the PBX's answer, so Frappe never says **Available** while the PBX has DND on. Transfer targets (005) and other tabs read it |
| 3 | Icon | Added to the navbar by the Desk bundle, next to the notifications bell, using Frappe's icon set |
| 4 | Recent calls | `freepbx.api.call_log.get_my_recent_calls(limit=5)` for the session user only |
| 5 | Dial pad | Any number typed is cleaned by the dialing rules in **FreePBX Settings** before it is dialed |

## Data

Writes `availability` and `availability_reset_on` on **FreePBX Telephony Agent**. Adds `dnd_on_code` and `dnd_off_code` (Data, defaults `*76`, `*77`) to **FreePBX Settings**. Listed in `data-model.md`.

## Phases

### Phase 0: check the PBX

- Confirm the DND feature codes on our FreePBX and that they work from a WebRTC extension, read only.
- Check whether "DND hints" are on (`core show hints` lists `*76305`) and what state a SIP.js subscription to it reports with DND on and off.

### Phase 1: the icon and the panel

- Build: the navbar icon and its dot, the panel with the dial pad and recent calls.
- Check automatically: a backend test that `get_my_recent_calls` returns only the session user's calls.
- Check by hand: open `/app`, the dot turns green after registration. Dial 302 from the panel.

### Phase 2: Away

- Build: the toggle, `set_availability(status)`, the DND feature code call.
- Check automatically: a backend test that `set_availability` changes only the session user's record.
- Check by hand: set **Away**, call 305 from a desk phone, it does not ring the browser or the desk phone. Set **Available**, it rings.

### Phase 3: follow DND set on a desk phone

- Build: the DND hint subscription from decision 1a, or the CDR fallback.
- Check automatically: Vitest that a hint state change sets **Away** and **Available**. With the fallback, a backend test that a `*76` CDR row sets **Away**.
- Check by hand: dial `*76` on the desk phone of extension 305. The browser dot turns amber. Dial `*77`, it turns green.

## Tests

- Unit: `get_my_recent_calls`, `set_availability`.
- Playwright: open the panel, switch to **Away**, the dot turns amber.

## Out of scope

- A full Telephony workspace in the sidebar. The **Call Log** list in Desk is enough for now.

## Open questions

None. Answered on 2026-11-28: **Away** never turns on by itself when the user is idle.

## Progress

- 2026-11-28: Spec written.
- 2026-11-28: Updated with your answers (Calls tab doctypes, Away follows DND both ways, recordings as private files, playable by users on the call and FreePBX Manager).
- 2026-11-28: Confirmed the user turns DND on and off from Frappe, and DND set on a desk phone also shows.
- 2026-11-28: Away stays on when the browser closes; a new login makes the user Available again.
- 2026-11-28: Open question answered: **Away** never turns on by itself when the user is idle.
- 2026-11-28: Away also resets to Available on the first softphone connection each day.
