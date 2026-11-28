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
| 1 | Away | Dial the FreePBX DND feature code from the browser (`*76` on, `*77` off, read from settings so they can change), so a desk phone on the same extension stops too. Open question 4 in `README.md` |
| 2 | Where it is stored | `availability` on **FreePBX Telephony**, so transfer targets (005) and other tabs see it |
| 3 | Icon | Added to the navbar by the Desk bundle, next to the notifications bell, using Frappe's icon set |
| 4 | Recent calls | `freepbx.api.call_log.get_my_recent_calls(limit=5)` for the session user only |
| 5 | Dial pad | Any number typed is cleaned by the dialing rules in **FreePBX Settings** before it is dialed |

## Data

Writes `availability` on **FreePBX Telephony**. Adds `dnd_on_code` and `dnd_off_code` (Data, defaults `*76`, `*77`) to **FreePBX Settings**. Listed in `data-model.md`.

## Phases

### Phase 0: check the PBX

- Confirm the DND feature codes on our FreePBX and that they work from a WebRTC extension, read only.

### Phase 1: the icon and the panel

- Build: the navbar icon and its dot, the panel with the dial pad and recent calls.
- Check automatically: a backend test that `get_my_recent_calls` returns only the session user's calls.
- Check by hand: open `/app`, the dot turns green after registration. Dial 302 from the panel.

### Phase 2: Away

- Build: the toggle, `set_availability(status)`, the DND feature code call.
- Check automatically: a backend test that `set_availability` changes only the session user's record.
- Check by hand: set **Away**, call 305 from a desk phone, it does not ring the browser or the desk phone. Set **Available**, it rings.

## Tests

- Unit: `get_my_recent_calls`, `set_availability`.
- Playwright: open the panel, switch to **Away**, the dot turns amber.

## Out of scope

- A full Telephony workspace in the sidebar. The **Call Log** list in Desk is enough for now.

## Open questions

1. Should **Away** turn on by itself when the user is idle? Default: no.

## Progress

- 2026-11-28: Spec written.
