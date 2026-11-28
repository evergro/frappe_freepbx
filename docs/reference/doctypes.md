---
title: Doctypes and fields
---
The doctypes this app owns or changes, as they are today. Planned doctypes are in [`specs/data-model.md`](../../specs/data-model.md).

## FreePBX Settings

A single doctype with the connection to the PBX. **Desk** > **FreePBX Settings** (`/app/freepbx-settings`).

| Field | What it holds | Notes |
| :--- | :--- | :--- |
| **Enabled** | Turns FreePBX calling on | When off, `get_sip_config` answers `configured: false` |
| **PBX Domain** | `pbx.landscapers.evergro.co.za` | Required when enabled. Saved in lower case |
| **WebSocket URL** | `wss://<domain>:8089/ws` | Fills itself when empty. Must start with `wss://` |
| **STUN Server** | Default `stun:stun.l.google.com:19302` | Helps the browser find its public address |
| **Country Code** | `27` | Digits only |
| **National Prefix** | `0` | `+27 82 …` is dialed as `082 …` |
| **International Prefix** | `00` | Used for numbers outside the country |

## CRM Telephony Agent (custom fields)

Added by `freepbx/install.py` on install and every migrate, only when CRM is installed. **Planned (spec 001):** moved to **FreePBX Telephony Agent** and removed.

| Field | What it holds | Notes |
| :--- | :--- | :--- |
| **FreePBX Extension** (`freepbx_extension`) | The extension the browser registers as | 2 to 8 digits, unique |
| **FreePBX Extension Password** (`freepbx_password`) | The extension's SIP secret | Password field, stored encrypted |

## Property setters

| Doctype | Field | Change |
| :--- | :--- | :--- |
| **CRM Telephony Agent** | `default_medium` | Option **FreePBX** added |
| **CRM Call Log** | `telephony_medium` | Option **FreePBX** added |

## Related pages

- [API methods](api.md)
- [Set up an extension](../guides/set-up-an-extension.md)
