# AI receptionist

Date: 2026-12-01
Status: **Phases 1 to 4 built and tested with OpenAI mocked.** The real-call hand checks wait for the owner's setup steps.

## Problem

Calls after hours, and calls nobody answers in time, go to voicemail or are lost. The office has one or two people on the phones, so a busy morning or an evening call from a new customer becomes a missed call (spec 012 counts them).

## Goal

- A named AI assistant answers the calls staff choose (after hours, overflow, or all calls), says it is an AI assistant and that the call is recorded, answers simple questions, takes a message, and hands the caller to a person when they ask or when it cannot help.
- Every AI call is a **Call Log** in the same history as every other call, linked to the caller, with its transcript and a short summary.
- Staff switch it off in one click, and it stops by itself when the month's spending cap is reached.

## How OpenAI's SIP connection works

From OpenAI's Realtime SIP guide (`https://developers.openai.com/api/docs/guides/realtime-sip`, formerly `platform.openai.com/docs/guides/realtime-sip`, read 2026-12-01) and its webhooks guide (`https://developers.openai.com/api/docs/guides/webhooks`):

1. Our SIP trunk sends the call to `sip:<project id>@sip.api.openai.com;transport=tls`. The project id is under **Settings** > **Project** > **General** on platform.openai.com and starts with `proj_`. The trunk must support TLS signalling and SRTP media.
2. OpenAI calls our webhook, created under **Settings** > **Project** > **Webhooks**, with the event `realtime.call.incoming`. Its `data` holds `call_id` and `sip_headers` (name and value pairs such as `From`, `To`, `Call-ID`). The guide says to treat the headers as untrusted. The newer GPT-Live flow sends `live.transport.incoming` with `data.session_id` instead.
3. Our server answers the call with `POST /v1/realtime/calls/{call_id}/accept` (body `{"type": "realtime", "model": ..., "instructions": ..., "audio": {"output": {"voice": ...}}}`), or refuses it with `POST /v1/realtime/calls/{call_id}/reject` (`status_code`, default 603). A refused call goes back to the PBX, which sends it on to its next destination.
4. While the call runs, our server can attach to it over a WebSocket, `wss://api.openai.com/v1/realtime?call_id={call_id}`, to receive the transcript and events and to send tool results.
5. Hand-off is `POST /v1/realtime/calls/{call_id}/refer` with `{"target_uri": "sip:..."}` or a `tel:` URI. Hang up is `POST /v1/realtime/calls/{call_id}/hangup`.
6. Webhooks follow the Standard Webhooks spec (`https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md`): headers `webhook-id`, `webhook-timestamp` and `webhook-signature`. The signature is `v1,` plus base64 HMAC-SHA256 of `<webhook-id>.<webhook-timestamp>.<raw body>`, keyed with the base64 part of the `whsec_…` secret. Several signatures may be listed, separated by spaces. OpenAI's SDK allows five minutes of clock difference. OpenAI retries a failed delivery for up to 72 hours and may send one event twice, so `webhook-id` is the key to drop repeats.

The owner picked the Realtime mini model (2026-12-01). OpenAI's models page lists it as `gpt-realtime-2.1-mini`, with SIP support, at USD 10 per million audio input tokens, USD 0.30 cached, and USD 20 per million audio output tokens (`https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini`, read 2026-12-01). The mini model works on the Realtime call flow (steps 2 to 5), so this spec uses that flow, not GPT-Live.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where it lives | In this app. It is a call on our PBX, logged as a **Call Log** like every other call, so it shares the call id rule, party matching and the Calls tab. A separate app would duplicate them |
| 2 | Which calls it answers | The PBX decides where a call goes, Frappe decides whether the AI takes it. The PBX sends the calls staff may want answered (closed hours, and ring groups that are not answered in time) to a custom trunk to OpenAI, with a SIP header `X-Evergro-Route: after-hours`, `overflow` or `direct`. Frappe accepts or rejects each call by the ticks on **AI Receptionist Settings**: **Answer after hours**, **Answer overflow**, **Answer every call**. A rejected call falls back to the PBX's next destination (voicemail). So staff change what the AI answers in Desk, without a PBX change. The header names are ours: assumed, confirm |
| 3 | Settings | A Single doctype **AI Receptionist Settings**. **FreePBX Settings** holds the PBX connection; the AI has its own key, secret, persona and cap, and a separate form lets a manager see it in one place. No standard doctype holds an AI persona |
| 4 | Persona | **Assistant name** (default **Thandi**, assumed, confirm), **Greeting** (the first sentence, holding the POPIA notice) and **Instructions** (what it may say and do) on the settings. The model gets the greeting and instructions on accept. No prices or promises in code |
| 5 | POPIA | The greeting must say it is an AI assistant and that the call is recorded. The default is "Hi, you're through to Evergro Landscapers. I'm Thandi, an AI assistant. This call is recorded to help us serve you. How can I help?". Saving a greeting without the words "AI" and "recorded" fails with a message that names them. The transcript is personal information: it is a field on **Call Log**, readable by the roles that read **Call Log** today |
| 6 | Hand-off | **Hand-off number** on the settings (a ring group or extension, for example the sales queue). The AI's `transfer_to_person` tool makes our server call `refer` with `sip:<number>@<pbx domain>`. When the hand-off target is closed (after hours), the AI takes a message instead |
| 7 | Call record | Only an answered call gets a **Call Log**: a rejected one goes back to the PBX, and the CDR sync (009) logs it there, so a second record would count it twice. The record has `id` `ai-<call_id>`, `type` **Incoming**, `medium` the **AI extension** label, `from` the caller's number from the `From` header, linked to the caller by `link_call`. The `summary` (standard field) holds the AI's summary. A repeat webhook finds the same record by `id` |
| 8 | Transcript and cost | Two custom fields on **Call Log**: `custom_transcript` (Long Text, read only) and `custom_ai_cost` (Float, USD, read only, from the session's token usage; not Currency, which would show the company's rand). No standard field holds either. `summary` holds the short summary and staff notes (spec 004), so the transcript needs its own field |
| 9 | Spending cap | **Monthly spending cap (USD)** on the settings, default 0, which means the AI answers nothing until the owner sets one. Spent this month is the sum of `custom_ai_cost` on this month's AI calls, read when a call comes in, not stored, so it cannot drift. At or over the cap every call is rejected and falls back to the PBX |
| 10 | Off switch | **Enabled** on the settings. Off rejects every call. Rejecting costs nothing: OpenAI bills tokens, and a rejected call uses none |
| 11 | Webhook | `freepbx.api.ai_receptionist.receive_event`, a guest method because OpenAI cannot log in. It checks the Standard Webhooks signature against **Webhook secret** first and answers 401 on a bad or old signature (5 minutes either way), before reading the body. Every event is stored as an **Integration Request** (standard, service **OpenAI Realtime**, `request_id` the `webhook-id`), so a repeat delivery is seen and skipped |
| 12 | Phase 1 is safe | Phase 1 logs events and works out the accept or reject decision, but makes no call to OpenAI: there is no API key on any site yet, and a call to `accept` costs money. Phase 2 sends the decision |
| 13 | Secrets | **OpenAI API key** and **Webhook secret** are Password fields, never logged, never returned by an API |

## Data

New Single doctype **AI Receptionist Settings** (module FreePBX):

| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | Check | The off switch. Default off |
| `answer_after_hours`, `answer_overflow`, `answer_every_call` | Check | Decision 2. Default: after hours on, the rest off |
| `assistant_name` | Data | Default **Thandi** |
| `greeting` | Small Text | Decision 5 |
| `instructions` | Long Text | What the assistant knows and may do |
| `model` | Data | Default `gpt-realtime-2.1-mini` |
| `voice` | Data | Default `marin` |
| `handoff_number` | Data | Ring group or extension for a person |
| `monthly_spending_cap` | Float | USD, as OpenAI bills. 0 answers nothing |
| `openai_project_id` | Data | `proj_…`, for the SIP URI the owner puts on the trunk |
| `openai_api_key` | Password | Phase 2 onwards |
| `webhook_secret` | Password | `whsec_…` from the OpenAI dashboard |
| `sip_uri` | Data, read only | `sip:<project id>@sip.api.openai.com;transport=tls`, shown so the owner can copy it |
| `webhook_url` | Data, read only | `https://<site>/api/method/freepbx.api.ai_receptionist.receive_event` |

Custom fields on **Call Log**: `custom_transcript` (Long Text, read only), `custom_ai_cost` (Float, USD, read only). Created in `after_migrate` with `create_custom_fields`, only when ERPNext is installed, like the Calls tab.

Reads and writes **Call Log** and **Integration Request** (standard). Listed in `data-model.md`.

## Phases

### Phase 0: check the site and the docs

- What `evergro.local` has: **Integration Request** fields, **Call Log** `summary` length, no field named `custom_transcript` yet. OpenAI's SIP guide read and cited above.

### Phase 1: settings, Call Log fields and the webhook that logs

- Build: **AI Receptionist Settings**, the two **Call Log** custom fields, `freepbx.services.ai_receptionist` (signature check, the answer decision, spent this month, the Call Log for an incoming call) and `freepbx.api.ai_receptionist.receive_event`. On `realtime.call.incoming` (or `live.transport.incoming`): work out the decision; when it is accept, make or find the **Call Log** `ai-<call_id>` and link the caller; store the decision (accept, or reject and why: off, no API key, cap reached, route not ticked) in the **Integration Request**. No request to OpenAI.
- Check automatically: a good signature passes, a wrong secret, a changed body, an old timestamp and a missing header fail with 401; a repeated `webhook-id` makes no second record; the decision for each of off, no key, cap reached, each route; spent this month adds only this month's AI calls; the greeting without "AI" or "recorded" cannot be saved; a non-manager cannot read the settings.
- Check by hand: on `evergro.local`, open **AI Receptionist Settings**, copy the webhook URL, post a signed test event with `curl` (the command is in the guide), and see the **Call Log** and the **Integration Request**.

### Phase 2: answer the call (needs the owner's steps)

- Build: on accept, `POST /v1/realtime/calls/{call_id}/accept` with the model, voice, greeting and instructions; on reject, `POST …/reject` with 486 so the PBX moves on. A background job attaches to `wss://api.openai.com/v1/realtime?call_id=…`, writes the transcript, the summary, the end time, the duration and `custom_ai_cost` from the usage.
- Check automatically: the requests built for accept and reject, with the HTTP call mocked; cost from a recorded usage event.
- Check by hand: one test call to the AI route from a staff mobile.

### Phase 3: hand-off and messages

- Build: the `transfer_to_person` and `take_message` tools; `refer` to the hand-off number; a message makes a **ToDo** for the **FreePBX Settings** fallback user and a classify question for unknown numbers (spec 010).
- Check by hand: ask the assistant for a person and get through to the ring group.

### Phase 4: dashboard and docs

- Build: **AI calls this month** and **AI spend this month** cards on the **Calls** workspace; guide and screenshots.

## Tests

- Unit: `freepbx/tests/test_ai_receptionist.py`.
- By hand: Phase 2 and 3 need the trunk and a real call.

## Out of scope

- Outgoing AI calls (reminders, follow-ups).
- Booking or changing visits by voice. The assistant takes a message; staff do the booking.
- A second language. The model can speak isiZulu or Afrikaans if the instructions allow it; testing that is a later spec.
- WhatsApp (item 23 in the build order).

## Open questions

1. **Persona name and voice.** Assumed, confirm: **Thandi**, voice `marin`.
2. **Which calls first.** Assumed, confirm: after hours only, until the owner has listened to a week of calls.
3. **Spending cap.** Assumed, confirm: 0 until the owner sets it; a suggestion is USD 20 a month to start.
4. **Route header.** Assumed, confirm: the PBX adds `X-Evergro-Route` on the custom trunk (decision 2). If FreePBX cannot add it per route, the fallback is one trunk per route and the route read from the `To` user part.
5. **What the assistant may say.** Prices, service areas and visit days. Assumed, confirm: no prices (pricing is per m², spec 019 in the portal); it takes the caller's name, address and what they need.
6. **Recording notice wording.** Assumed, confirm: the default greeting in decision 5. The lawyer review (build order item 17g) should check it.

## Owner's setup steps (before Phase 2)

Nothing here is done by an agent: each step touches the PBX, the OpenAI account or a secret.

1. **OpenAI project.** On platform.openai.com, create a project (or pick one) for Evergro. Copy its **Project ID** (`proj_…`) from **Settings** > **Project** > **General**.
2. **Billing limit.** In the same project, set a monthly budget a little above the cap you will set in Frappe, so OpenAI also stops it.
3. **API key.** Create a project API key. In Desk, open **AI Receptionist Settings** and paste it into **OpenAI API key**, and the project id into **OpenAI project ID**. Save. Never paste it anywhere else.
4. **Webhook.** In **Settings** > **Project** > **Webhooks**, add an endpoint with the **Webhook URL** shown on **AI Receptionist Settings** (`https://erp.landscapers.evergro.co.za/api/method/freepbx.api.ai_receptionist.receive_event`), subscribed to `realtime.call.incoming`. Copy the signing secret (`whsec_…`, shown once) into **Webhook secret**. Save.
5. **PBX trunk (asked first, per the PBX rule).** In FreePBX, **Connectivity** > **Trunks** > **Add Trunk** > **Custom Trunk**, named `openai-realtime`, dial string `sip:<project id>@sip.api.openai.com;transport=tls`. The trunk needs TLS on port 5061 and SRTP (PJSIP transport `0.0.0.0-tls` with a valid certificate, media encryption SRTP via in-SDP). Allow outbound TLS from the PBX to `sip.api.openai.com` in the PBX firewall.
6. **Routes on the PBX.** Point the closed-hours side of the inbound route's time condition, and the no-answer destination of the ring group, at the trunk (through a Misc Destination or custom context that adds `X-Evergro-Route: after-hours` or `overflow`). Keep voicemail as the destination after the AI, so a rejected call still reaches voicemail.
7. **Switch on.** In **AI Receptionist Settings**, read the greeting and instructions, set **Monthly spending cap**, tick what to answer and tick **Enabled**.
8. **Test.** Call the business number after hours from a mobile. Then tell the agent so Phase 2's hand checks can run.

## Progress

- 2026-12-01: Spec written. OpenAI's SIP and webhook guides read and cited.
- 2026-12-01: Phase 0 on `evergro.local`. **Integration Request** has `integration_request_service`, `request_id`, `status`, `data`, `output`, `reference_doctype` and `reference_docname`, read by System Manager only (551 rows from other apps). **Call Log** `summary` is a TEXT column, so length was not the reason for a transcript field; the reason is that `summary` holds the short summary and staff notes. No `custom_` field on **Call Log** before this spec.
- 2026-12-01: Phase 1 done. **AI Receptionist Settings** (defaults: off, after hours ticked, cap 0, Thandi, `gpt-realtime-2.1-mini`, `marin`), `custom_transcript` and `custom_ai_cost` on **Call Log**, `freepbx.services.ai_receptionist` and the guest webhook `freepbx.api.ai_receptionist.receive_event`. No request goes to OpenAI. 15 tests in `test_ai_receptionist.py` (signature good, wrong secret, changed body, other id, old and future time, missing header, bad secret; each decision; spent this month counts only this month; one Call Log and one Integration Request per event; a repeat is skipped; a rejected call has no Call Log; other events ignored; no HTTP request; the endpoint is guest and POST only; 401 without a signature; greeting rule; managers only). Differs from plan: only an accepted call gets a **Call Log**, because a rejected call goes back to the PBX and the CDR sync logs it there, and two records would count it twice on the dashboard (decision 7 updated). Hand check on `evergro.local` with a dev-only secret (not in the repo): a signed event answers `reject`, `switched off`, with an **Integration Request**; the same `webhook-id` again answers `duplicate`; no signature gives 401; GET gives 403. Open for Phase 2: when the AI answers, the CDR sync may also log the PBX leg to the OpenAI trunk under the fallback user; Phase 2 must match it to the `ai-` record or skip it.

- 2026-12-01 (22:00 run, owner: build all the phases): Phases 2 to 4 built on `feat/013-ai-phases-2-4`. `freepbx.services.openai_realtime` (accept, reject, refer, cost, the two tools), `ai_call_session` (the call over the WebSocket, run in the `long` queue; transcript, cost, summary and end time saved on the Call Log) and `ai_message` (the ToDo and the classify question). Added to the plan: three cost rates on the settings (USD per million tokens, so no price is in code), text tokens priced like audio tokens so the cap can only be over-cautious, the model speaks the greeting first, and hand-off is not offered on the after-hours route (decision 6). Phase 4: number cards **AI calls this month** and **AI spend this month (USD)** on the Calls workspace. 31 tests across `test_ai_receptionist.py` and `test_ai_call_session.py`, none reaches OpenAI (`post` is replaced). The old Phase 1 test that no request goes out became one that a request goes out through `openai_realtime.post` once. Not checked against a real call: the event names on the WebSocket (`conversation.item.input_audio_transcription.completed`, `response.output_audio_transcript.done`, `response.done` with `usage`) come from OpenAI's Realtime reference, not from a live session, so the first owner test call must be read before the transcript and cost are trusted. Summary text exists only when the assistant takes a message.
