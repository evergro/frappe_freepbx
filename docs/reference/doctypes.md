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
| **Match Digits** | `9` | How many trailing digits identify a number, so `+27 82 555 0142` and `082 555 0142` are the same person |
| **Confirm Before Calling** | On | Asks **Call …?** before a click on a phone number link or call icon in Desk starts a call |
| **Transfer Targets** | Table of **FreePBX Transfer Target** | Ring groups and queues offered under **Transfer** on a call |
| **DND On Code** (`dnd_on_code`) | Default `*78` | The FreePBX **DND Activate** feature code, dialed when a user picks **Away**. Never the **DND Toggle** code (`*76` on our PBX): a toggle would turn DND off for someone who already had it on. Digits, `*` and `#` only |
| **DND Off Code** (`dnd_off_code`) | Default `*79` | The **DND Deactivate** feature code, dialed when a user picks **Available**, and on the first connection each day and after each login |
| **DND Toggle Code** (`dnd_toggle_code`) | Default `*76` | Never dialed. FreePBX names each user's DND hint after it (`*76305` for 305), and the phone subscribes to that hint to follow DND set on a desk phone |
| **Sync Call History** (`cdr_sync_enabled`) | Turns the CDR sync on | Every 5 minutes. See [Sync call history](../guides/call-history.md) |
| **Fallback User** (`fallback_user`) | Default `Administrator` | Gets calls on extensions that no **FreePBX Telephony Agent** owns |
| **PBX Time Zone** (`cdr_time_zone`) | Default `UTC` | The time zone FreePBX writes call times in. Must be a real time zone name |
| **Last Sync** (`last_cdr_sync`) | When the last run started | Read only. The next run reads calls that ended after this, less 10 minutes. Does not move when a run fails |
| **Database Host**, **Database Port** (`cdr_host`, `cdr_port`) | Production `10.0.0.32`, `3306`. Dev `127.0.0.1`, `13306` (the SSH tunnel) | Required when the sync is on |
| **Database Name** (`cdr_database`) | Default `asteriskcdrdb` | |
| **Database User**, **Database Password** (`cdr_user`, `cdr_password`) | The read-only login `frappe_cdr` | The password is a Password field, stored encrypted |
| **Recordings URL** (`recording_base_url`) | Production `http://10.0.0.32:8090/`, dev `http://127.0.0.1:18090/` | The PBX's private recordings folder (spec 009) |
| **Recordings User**, **Recordings Password** (`recording_user`, `recording_password`) | The login for that folder | The password is a Password field, stored encrypted |

Nobody but Administrator can delete a **Call Log** or a FreePBX **CRM Call Log**, and the facts of a call (`id`, `type`, `from`, `to`, `medium`, times, `duration`, `status`, `recording_url`, the owner) can't be edited by hand. See [Sync call history](../guides/call-history.md#4-call-logs-cant-be-changed).

**Call Log** `recording_url` is lengthened to 255 characters by a property setter (`install.py`, `lengthen_recording_url`), because a recording link names the call and the PBX file and is longer than a Data field's 140. It is not a custom field.

### FreePBX Transfer Target

A row in **Transfer Targets**.

| Field | What it holds | Notes |
| :--- | :--- | :--- |
| **Label** | `Sales queue` | What staff see in the **Transfer** list |
| **Number** | `600` | The ring group or queue number on FreePBX. Digits, `*` and `#` only |

## FreePBX Call Classification

One record per number that matched nobody, so the number is asked about once (spec 010). Named by its match key. Opened from the user's **ToDo** **Classify this number: …** (`/app/freepbx-call-classification/<match key>`). Only the user asked and a **FreePBX Manager** can see it. Every field is set by the app.

| Field | What it holds | Notes |
| :--- | :--- | :--- |
| **Number** (`display_number`) | The number as FreePBX gave it on the first call | The record's title |
| **Match Key** (`number`) | The last **Match Digits** digits | Unique |
| **Asked** (`user`) | Who must classify it | The user on the first call |
| **Status** (`status`) | **Open**, **Classified** or **Disregarded** | **Disregarded** numbers are never asked about again |
| **Classified As** (`classified_as`) | **Lead**, **Customer** or **Supplier** | Set by **Classify** |
| **Record Type**, **Record** (`reference_doctype`, `reference_name`) | The record that was made or picked | A **CRM Lead** on a site without ERPNext |

Until a number is classified, its calls link to the classification in their **Links** table.

## FreePBX Telephony Agent

One record per staff user who can make calls. **Desk** > search **FreePBX Telephony Agent** (`/app/freepbx-telephony-agent`). The List view shows each agent's extension and availability. The Report view (`/app/freepbx-telephony-agent/view/report`) shows every field. The record is named by the user.

| Field | What it holds | Notes |
| :--- | :--- | :--- |
| **User** (`user`) | The staff member | Required, one record per user |
| **User Name** (`user_name`) | The user's full name | Fetched from the user, read only |
| **Extension** (`extension`) | The extension the browser registers as, for example `305` | 2 to 8 digits, unique |
| **Extension Password** (`extension_password`) | The extension's SIP secret | Password field, stored encrypted |
| **Enabled** (`enabled`) | Whether the browser registers | On by default. Saving an enabled agent gives the user the **FreePBX Agent** role |
| **Availability** (`availability`) | **Available** or **Away** | Default **Available**. Set from the [phone panel](../guides/phone-panel.md), and only after the PBX took the DND code, so it matches the PBX. Other agents see it in **Transfer** |
| **Availability Reset On** (`availability_reset_on`) | The day the phone last dialed the DND off code to make the user **Available** | Read only. Cleared on each login, so the next connection resets the user |
| **Call Receiving Device** (`call_receiving_device`) | **Computer** or **Phone** | **Computer**: the browser rings. **Phone**: only the desk phone rings |

Users with **System Manager** or **FreePBX Manager** see and change every agent. A user with only **FreePBX Agent** can read their own record and no one else's.

## Roles

| Role | For |
| :--- | :--- |
| **FreePBX Agent** | Staff with an extension. Added to the user when an enabled agent is saved |
| **FreePBX Manager** | Admins of this app. Full access to **FreePBX Telephony Agent**, read on every **Call Log** (added on migrate), and the **Calls** workspace with its reports |

## CRM Telephony Agent

This app no longer adds fields to **CRM Telephony Agent**. A patch copied each extension and password to **FreePBX Telephony Agent**, then removed the custom fields and the old stored passwords. Set extensions on **FreePBX Telephony Agent**.

## Calls tab (custom fields)

Added by `freepbx/install.py` on every migrate, only when ERPNext is installed, on **Customer**, **Supplier**, **Lead** and **Contact**.

| Field | What it is |
| :--- | :--- |
| `custom_calls_tab` | Tab Break **Calls**, the last tab. Hidden until the record is saved |
| `custom_calls_html` | HTML field the form script `public/js/desk/calls_tab.js` draws the calls into |

## Records

Added by `freepbx/install.py` on every migrate, only when ERPNext is installed. Staff can add more in Desk at **Telephony Call Type** > **New**, and they show in the outcome list after the next page load.

| Doctype | Records | Used for |
| :--- | :--- | :--- |
| **Telephony Call Type** | **Quote requested**, **Schedule confirmed**, **Needs a call back**, **No action** | The outcome picked after a call, saved in `type_of_call` on **Call Log** |

## AI Receptionist Settings

A Single doctype for the AI assistant (spec 013). **FreePBX Manager** and **System Manager** read and write it. Fields, defaults and what each does are in [AI receptionist](../guides/ai-receptionist.md#2-the-settings). Saving checks that the greeting has the words **AI** and **recorded**, that the cap is not below 0, and fills **SIP URI** and **Webhook URL**. The cost rates (USD per million tokens, defaults 10, 0.3 and 20) are on the same form.

Each webhook event is stored as an **Integration Request** with service **OpenAI Realtime**, `request_id` the `webhook-id`, and the decision in `output`.

## Calls workspace

Shipped as JSON in `freepbx/freepbx/` and loaded on migrate, so they need no data entry. A change to one of these files needs a newer `modified` value, or migrate keeps the old copy.

| Kind | Records |
| :--- | :--- |
| **Workspace** | **Calls**, for **FreePBX Manager** and **System Manager** |
| **Number Card** | 20 cards, listed in [Calls dashboard](../guides/calls-dashboard.md) |
| **Dashboard Chart** | **Calls per day**, **Missed calls per day**, **Calls by status this month**, **Calls per agent**, **Busiest hours** |
| **Report** | **Missed Calls to Return**, **Calls per Agent**, **Calls by Hour** (script reports on **Call Log**) |

## Call Log custom fields

Added by `freepbx/install.py` on every migrate, only when ERPNext is installed (spec 013).

| Field | Type | Holds |
| :--- | :--- | :--- |
| `custom_transcript` (**Transcript**) | Long Text, read only | An AI call's transcript (filled from Phase 2) |
| `custom_ai_cost` (**AI Cost (USD)**) | Float, read only | What an AI call cost, added up for **Monthly Spending Cap (USD)** |

## Property setters

Added by `freepbx/install.py` on every migrate, only when CRM is installed.

| Doctype | Field | Change |
| :--- | :--- | :--- |
| **CRM Call Log** | `telephony_medium` | Option **FreePBX** added |

## Related pages

- [API methods](api.md)
- [Set up an extension](../guides/set-up-an-extension.md)
