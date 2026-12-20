---
title: API methods
---
The whitelisted methods the app has today. All need a logged-in user, and all work out the user from the session. Planned methods are listed in each spec and move here when they are built.

### get_sip_config

`freepbx.api.softphone.get_sip_config()`

Returns the SIP details of the logged-in user's own **FreePBX Telephony Agent**. POST.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The user comes from the session |

Response: `{"configured": false}` when FreePBX is off, or the user has no enabled agent with a password. Otherwise `configured`, `domain`, `wss_url`, `stun`, `extension`, `password`, `display_name`, `country_code`, `national_prefix`, `international_prefix`, `availability` (`Available` or `Away`, from the agent), `dnd_on_code`, `dnd_off_code` and `dnd_toggle_code` (from **FreePBX Settings**), `reset_availability` (true on the first call each day and the first after a login: the phone then dials `dnd_off_code` once it registers; asking marks the day as done), and `call_types`: the names of every **Telephony Call Type** that is not cancelled, oldest first, for the outcome list after a call. `call_types` is empty without ERPNext.

```js
const config = await frappe.xcall("freepbx.api.softphone.get_sip_config");
```

### get_my_recent_calls

`freepbx.api.call_log.get_my_recent_calls(limit=5)`

The session user's own latest calls, newest first, for the phone panel. GET. A user sees only calls where they are the **Employee User Id** on a **Call Log** (or the caller or receiver on a **CRM Call Log** when ERPNext is not installed). Nobody can ask for another user's calls.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `limit` | int | Default 5. Kept between 1 and 20 |

Response: a list of `{"doctype", "name", "direction", "status", "number", "start_time", "title", "needs_outcome"}`. `number` is the other end of the call. `title` is the name of the linked Contact, else the first linked record, else `null`. `needs_outcome` is true for a **Completed** **Call Log** with no **Type Of Call**, and always false on a **CRM Call Log**, which has no outcome.

```js
const { message } = await frappe.call({ method: "freepbx.api.call_log.get_my_recent_calls", type: "GET", args: { limit: 5 } });
```

### set_availability

`freepbx.api.softphone.set_availability(status)`

Saves **Available** or **Away** on the session user's own **FreePBX Telephony Agent**. POST. The phone calls it only after the PBX took the DND code (`*78` or `*79`), so Frappe never says **Available** while DND is on. Fails with `PermissionError` when the user has no enabled agent.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `status` | `"Available"` or `"Away"` | Anything else fails with **Availability must be Available or Away.** |

Response: `{"availability": "Away"}`.

```js
await frappe.xcall("freepbx.api.softphone.set_availability", { status: "Away" });
```

### get_transfer_targets

`freepbx.api.softphone.get_transfer_targets()`

Who a call can be transferred to. GET. Fails with `PermissionError` when the user has no **FreePBX Telephony Agent**.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The user comes from the session |

Response: `{"ring_groups": [{"label", "number"}], "colleagues": [{"name", "extension", "status"}]}`. `ring_groups` is the **Transfer Targets** table in **FreePBX Settings**. `colleagues` is every other enabled agent, by name. `status` is `On a call` when they have a **Call Log** in **In Progress**, else their **Availability** (`Available` or `Away`). Nothing is read from the PBX, and no password is returned.

```js
const { message } = await frappe.call({ method: "freepbx.api.softphone.get_transfer_targets", type: "GET" });
```

### start_call

`freepbx.api.call_log.start_call(number, direction)`

Creates the call record for a call that is starting: an ERPNext **Call Log** when ERPNext is installed, else a **CRM Call Log**. The `id` is `fpbx-` and 12 random characters. An outgoing **Call Log** starts as **Queued**, an incoming one as **Ringing**, and `employee_user_id` is the session user. POST. Fails with **No FreePBX extension is set for your user.** when the user has no enabled agent.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `number` | string | The other person's number. Cleaned to digits and `+*#()-. `, at most 20 characters |
| `direction` | `"Incoming"` or `"Outgoing"` | Anything else fails with **Invalid call direction** |

Response: `{"name": ..., "contact": {"doctype", "name", "title"} or null, "party": {...} or null, "match_digits": 9}`. Every Contact, Lead, Customer and Supplier (and, with CRM installed, CRM Lead and CRM Deal) whose number ends in the same `match_digits` digits is added to the **Call Log** `links`. `contact` is the first matching Contact (the person). `party` is the first Customer, Supplier or Lead, in that order.

### update_call

`freepbx.api.call_log.update_call(call_id, status)`

Moves a call forward: **Ringing**, **In Progress**, then a final status. A status never moves back, and a final status never changes. **In Progress** resets the start time, so the duration is talk time. Times come from the server clock. POST. Only the user on the call or a **FreePBX Manager** may update it, others get `PermissionError`.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `call_id` | string | The name returned by `start_call` |
| `status` | string | `Queued`, `Ringing`, `In Progress`, `Completed`, `Failed`, `Busy`, `No Answer`, `Canceled` |

Response: `{"name": ..., "status": ...}` with the status the call has after the update. Once the call has a final status, it also has `classification`: the match key of a **FreePBX Call Classification** the user should answer now, because the number matched nobody (spec 010), or `null`, and `classify_as`: what it can become (`Lead`, `Customer`, `Supplier`, or only `Lead` without ERPNext).

### save_wrap_up

`freepbx.api.call_log.save_wrap_up(call_id, notes="", outcome=None)`

Saves the notes and the outcome of a call. On a **Call Log** the notes go in `summary` and the outcome in `type_of_call`. The phone calls it while the user types, so an empty `outcome` keeps the one already saved. On a **CRM Call Log** (a site without ERPNext) the notes go in an **FCRM Note** linked from `note`, and `outcome` is ignored. POST. Only the user on the call or a **FreePBX Manager** may save, others get `PermissionError`. An outcome that is not a **Telephony Call Type** fails with `LinkValidationError`.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `call_id` | string | The name returned by `start_call` |
| `notes` | string | Replaces the notes saved before |
| `outcome` | string | A **Telephony Call Type**, for example `Schedule confirmed`. Optional |

Response: `{"name": ..., "notes": ..., "outcome": ...}`.

```js
await frappe.xcall("freepbx.api.call_log.save_wrap_up", { call_id, notes: "Thursday 9:00", outcome: "Schedule confirmed" });
```

### add_task

`freepbx.api.call_log.add_task(call_id, title, due_date=None)`

Makes a task for the logged-in user from a call they were on. Next to a **Call Log** it is a **ToDo** allocated to the user, with the title as its description, referencing the first matched Customer, Supplier or Lead on the call's `links`, else the Contact, else the **Call Log** itself. Next to a **CRM Call Log** (a site without ERPNext) it is a **CRM Task** assigned to the user, linked to the call's CRM Lead or CRM Deal when it has one. POST. Only the user on the call or a **FreePBX Manager** may add one, others get `PermissionError`. An empty title fails with **Write what the task is.** A **CRM Task** also needs create permission on **CRM Task**.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `call_id` | string | The name returned by `start_call` |
| `title` | string | What needs doing. Escaped before it goes in the ToDo description |
| `due_date` | string | `YYYY-MM-DD`. Optional |

Response: `{"doctype": "ToDo" or "CRM Task", "name": ..., "reference_title": ...}`. `reference_title` is the name of the linked person, or `null` when the task is linked to the call.

```js
const task = await frappe.xcall("freepbx.api.call_log.add_task", { call_id, title: "Send the quote", due_date: "2026-12-01" });
```

### get_calls

`freepbx.api.call_log.get_calls(doctype, name, limit=20, start=0)`

The calls for the **Calls** tab: every **Call Log** linked to the record, plus those linked to its Contacts for a Customer, Supplier or Lead, newest first. GET. Fails with `PermissionError` when the user cannot read the record, and refuses doctypes other than Customer, Supplier, Lead and Contact.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `doctype` | string | `Customer`, `Supplier`, `Lead` or `Contact` |
| `name` | string | The record |
| `limit`, `start` | int | Paging. `limit` is at most 100 |

Response: a list of `{name, type, status, duration, start_time, from, to, employee_user_id, user_name, type_of_call, recording_url}`. `recording_url` is empty unless the user was on the call or is a **FreePBX Manager**.

### is_call_integration_enabled (override)

`crm.integrations.api.is_call_integration_enabled()`, answered by `freepbx.overrides.is_call_integration_enabled`.

Returns CRM's own answer plus `integrations.freepbx`, true when **FreePBX Settings** > **Enabled** is ticked and the session user has an enabled **FreePBX Telephony Agent**. CRM shows its **Make a Call** buttons when any integration is true, so a user without an extension never gets a button that would fall through to Twilio.

### disregard_number

`freepbx.api.classification.disregard_number(classification_name)`

Marks an unknown number **Disregarded**, so it is never asked about again, and closes its **ToDo**. POST. Only the user asked and a **FreePBX Manager**; anyone else gets `PermissionError`. Fails when the number is not **Open**.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `classification_name` | string | The **FreePBX Call Classification**, named by the match key, for example `715550163` |

Response: `{name, status}`.

### classify_number

`freepbx.api.classification.classify_number(classification_name, classify_as, name="", existing="")`

Makes a **Lead**, **Customer** or **Supplier** for an unknown number, or adds the number to an existing Customer or Supplier, then links every call from the number to it and closes the **ToDo**. POST. Only the user asked and a **FreePBX Manager**. The record is made with the user's own permissions, so a user who can't create a Supplier in Desk gets `PermissionError` here too. Without ERPNext only `Lead` is allowed, and it makes a **CRM Lead**.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `classification_name` | string | The match key, for example `715550167` |
| `classify_as` | string | `Lead`, `Customer` or `Supplier` |
| `name` | string | The new record's name. Required unless `existing` is given |
| `existing` | string | A Customer or Supplier to add the number to |

Response: `{doctype, name, title, calls}`, where `calls` is how many calls were linked.

### find_records

`freepbx.api.classification.find_records(doctype, text)`

Up to 6 Customers or Suppliers the user can read whose name contains `text`, for **Add to …** on the phone. GET.

Response: a list of `{name, title}`.

### get_recording

`freepbx.api.recording.get_recording(call_id)`

Streams a call's recording from FreePBX. GET. Only the user on the call and a **FreePBX Manager** may play it; anyone else gets `PermissionError` (HTTP 403). The file is the one named in the saved call's `recording_url`, so a `file` argument in the request is ignored. The browser's `Range` header is passed to the PBX, so the answer is 206 with `Content-Range` for part of the file, which lets the player show the length and seek. The response is never cached (`Cache-Control: private, no-store`).

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `call_id` | string | The **Call Log** (or, without ERPNext, **CRM Call Log**) name |

Response: the audio as the PBX stores it, `audio/x-wav`. `DoesNotExistError` when the call has no recording or the PBX has no file.

```sh
# A logged-in session, first 100 bytes
curl -b cookies.txt -H 'Range: bytes=0-99' 'https://<site>/api/method/freepbx.api.recording.get_recording?call_id=cdr-1795938154.185-305'
```

### get_recording_url (override)

`crm.integrations.api.get_recording_url(call_log_name)`, answered by `freepbx.overrides.get_recording_url`.

CRM's **Listen** button and audio player use this link for every recording. A **CRM Call Log** with **Telephony Medium** `FreePBX` is streamed like `get_recording`, with the same check on who may listen. Any other medium, such as Twilio, goes to CRM's own method unchanged.

### Calls dashboard cards

`freepbx.api.dashboard.get_average_answer_time(filters=None)`, `get_average_talk_time(filters=None)`, `get_last_sync(filters=None)`, `get_sync_errors_today(filters=None)`

The methods behind the four **Custom** number cards, which must return a number `value` with `fieldtype` `Int` because Desk formats it as a number and throws on text, on the [Calls dashboard](../guides/calls-dashboard.md), the only ones a filter cannot express. Every other card is a **Document Type** card or, for **Not called back**, a **Report** card. Only a **FreePBX Manager** or **System Manager**; anyone else gets `PermissionError`.

| Method | Response |
| :--- | :--- |
| `get_average_answer_time`, `get_average_talk_time` | `{value, fieldtype, route, route_options}`. `value` is this week's average in whole seconds, an `Int` (0 when there are no calls). `route` opens the **Call Log** list of the calls it averages |
| `get_last_sync` | `{value, fieldtype, route}`. `value` is the whole minutes since the call history sync last ran, an `Int`. It is 0 when **Sync Call History** is off or has never run. `route` opens **FreePBX Settings** |
| `get_sync_errors_today` | `{value, fieldtype}`, plus a route to the **Error Log** list of those errors when the user can read it. It stays a **Custom** card because a **Document Type** card on **Error Log** would vanish for a manager who cannot read it |

The script reports **Missed Calls to Return**, **Calls per Agent** and **Calls by Hour** check the same roles.

### receive_event

`freepbx.api.ai_receptionist.receive_event()`

The webhook OpenAI calls for each Realtime SIP call event ([AI receptionist](../guides/ai-receptionist.md), spec 013). POST only. The only guest method in the app: OpenAI cannot log in, so the Standard Webhooks signature is the check. A missing, wrong or older than five minutes signature gets `AuthenticationError` (HTTP 401) before the body is read.

| Header | Notes |
| :--- | :--- |
| `webhook-id` | The event id. A second delivery with the same id is skipped |
| `webhook-timestamp` | Unix seconds |
| `webhook-signature` | `v1,<base64 HMAC-SHA256>`, keyed with **AI Receptionist Settings** > **Webhook Secret** |

Body: the OpenAI event. `realtime.call.incoming` and `live.transport.incoming` are decided; any other type is logged and ignored.

Response: `{action, reason, call_id, call_log, sent_to_openai}`, where `action` is `accept` or `reject`, `reason` is `answer`, `switched off`, `no API key`, `spending cap reached` or `route … is not ticked`, and `call_log` is the **Call Log** made for an accepted call. `sent_to_openai` is always false until Phase 2. `{action: "duplicate"}` for a repeat, `{action: "ignored"}` for another event.

## Related pages

- [Doctypes and fields](doctypes.md)
- [How a call works](../introduction/how-it-works.md)
