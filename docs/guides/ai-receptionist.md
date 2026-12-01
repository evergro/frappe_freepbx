---
title: AI receptionist
---
The AI receptionist is an assistant that answers the calls staff choose (after hours, calls nobody picked up in time, or every call) through OpenAI's Realtime voice model. Today it logs each call OpenAI offers and decides whether it would answer; answering the call is **Planned** (spec 013, Phase 2), after the owner connects the PBX and the OpenAI account.

To find it: search **AI Receptionist Settings** in the Desk search bar (`/app/ai-receptionist-settings`). Only **FreePBX Manager** and **System Manager** can open it.

## 1. Before you start

- The site has ERPNext, because each AI call is a **Call Log**.
- The owner has done the setup steps in [spec 013](../../specs/013-ai-receptionist.md#owners-setup-steps-before-phase-2): the OpenAI project, the API key, the webhook and the PBX trunk.

## 2. The settings

| Field | What it holds | Notes |
| :--- | :--- | :--- |
| **Enabled** | The off switch | Off: every call goes back to the PBX and on to voicemail |
| **Answer After Hours**, **Answer Overflow**, **Answer Every Call** | Which calls it takes | The PBX marks each call it sends with a route. A call whose route is not ticked goes back to the PBX |
| **Monthly Spending Cap (USD)** | The most it may spend this month | 0 answers nothing. The month's spend is added up from the AI calls' **AI Cost (USD)** |
| **Assistant Name**, **Greeting**, **Instructions** | The persona | The greeting must contain the words **AI** and **recorded**, or saving fails with **The greeting must tell the caller it is an AI assistant and that the call is recorded** |
| **Model**, **Voice** | OpenAI's model and voice | `gpt-realtime-2.1-mini`, `marin` |
| **Hand-off Number** | A ring group or extension | Where a caller goes when they ask for a person (**Planned**, Phase 3) |
| **OpenAI Project ID**, **OpenAI API Key**, **Webhook Secret** | The OpenAI account | The key and secret are stored encrypted and never shown again |
| **SIP URI**, **Webhook URL** | Filled in on save | Copy them into the PBX trunk and the OpenAI webhook |

<picture>
  <source srcset="../images/guides/ai-receptionist-settings-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/ai-receptionist-settings-light.webp" alt="The AI Receptionist Settings form, marked Disabled: Enabled unticked, Answer After Hours ticked, Answer Overflow and Answer Every Call unticked, Monthly Spending Cap (USD) 0.00, Assistant Name Thandi, the greeting that says Thandi is an AI assistant and the call is recorded, Model gpt-realtime-2.1-mini, Voice marin and an empty Hand-off Number">
</picture>

## 3. What happens when OpenAI offers a call

1. OpenAI sends `realtime.call.incoming` to the **Webhook URL**. A request without a valid signature from the **Webhook Secret**, or signed more than five minutes ago, gets HTTP 401 and changes nothing.
2. The app decides: answer, or not and why (**switched off**, **no API key**, **spending cap reached**, or the route is not ticked).
3. For a call it answers, it makes a **Call Log** named `ai-<call id>`, **Incoming**, **Ringing**, medium **AI receptionist**, linked to whoever has the caller's number. A call it does not answer goes back to the PBX, and the [call history sync](call-history.md) logs it from there.
4. It stores the event and the decision as an **Integration Request**, service **OpenAI Realtime**. OpenAI may send one event twice; the second copy is skipped.

> **Note:** Today the decision is only logged (`"sent_to_openai": false` in the **Integration Request** output). No call is answered and nothing is spent until Phase 2.

## 4. Send a test event

On a dev site, with a **Webhook Secret** saved, this signs and sends a fake call. It needs Python and `curl`.

```sh
# Run from the bench folder; SECRET is the whsec_… value saved on the dev site
SECRET='whsec_...' ID=msg_test_1 TS=$(date +%s)
BODY='{"type":"realtime.call.incoming","data":{"call_id":"rtc_test_1","sip_headers":[{"name":"From","value":"<sip:+27715550199@pbx>"},{"name":"X-Evergro-Route","value":"after-hours"}]}}'
SIG=$(python3 -c "import base64,hmac,hashlib,sys;k=base64.b64decode(sys.argv[1][6:]);print('v1,'+base64.b64encode(hmac.new(k,f'{sys.argv[2]}.{sys.argv[3]}.{sys.argv[4]}'.encode(),hashlib.sha256).digest()).decode())" "$SECRET" "$ID" "$TS" "$BODY")
curl -s -X POST http://evergro.local:8000/api/method/freepbx.api.ai_receptionist.receive_event -H 'Content-Type: application/json' -H "webhook-id: $ID" -H "webhook-timestamp: $TS" -H "webhook-signature: $SIG" --data "$BODY"
```

On a site where the assistant is off, the answer is `{"message": {"action": "reject", "reason": "switched off", "call_id": "rtc_test_1", "call_log": null, "sent_to_openai": false}}` and an **Integration Request** for `msg_test_1` appears in **Integration Request** (System Manager only). Send it again and the answer is `{"action": "duplicate"}`. Without the signature headers the answer is HTTP 401.

## 5. Related pages

- [Calls dashboard](calls-dashboard.md)
- [Classify an unknown number](classify-a-number.md)
- [API methods](../reference/api.md)
- [Doctypes and fields](../reference/doctypes.md)
