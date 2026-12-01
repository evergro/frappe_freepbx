"""The requests we send to OpenAI's Realtime SIP API and what we read back (spec 013).

Only this file talks to OpenAI. Tests replace `post` and `connect`, so no test spends money."""

import json

import frappe
import requests
from frappe import _

API_BASE = "https://api.openai.com/v1/realtime"
SOCKET_BASE = "wss://api.openai.com/v1/realtime"
REQUEST_TIMEOUT_SECONDS = 10
# 486 Busy Here: the PBX then moves the call on to its next destination
REJECT_STATUS_CODE = 486
TOKENS_PER_UNIT = 1_000_000

TRANSFER_TOOL = {
	"type": "function",
	"name": "transfer_to_person",
	"description": "Hand the call to a person at Evergro. Use it when the caller asks for a person or when you cannot help.",
	"parameters": {"type": "object", "properties": {}},
}
MESSAGE_TOOL = {
	"type": "function",
	"name": "take_message",
	"description": "Save a message for the Evergro team. Use it when the caller leaves details or when nobody is in to take the call.",
	"parameters": {
		"type": "object",
		"properties": {
			"caller_name": {"type": "string"},
			"address": {"type": "string"},
			"need": {"type": "string", "description": "What the caller needs"},
			"callback_number": {"type": "string"},
			"summary": {"type": "string", "description": "One or two sentences about the call"},
		},
		"required": ["need"],
	},
}


def get_headers(api_key: str) -> dict:
	return {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}


def post(path: str, api_key: str, payload: dict | None = None):
	"""One request to OpenAI. A failure raises, so the caller sees it near the cause."""
	response = requests.post(
		f"{API_BASE}/{path}",
		headers=get_headers(api_key),
		json=payload or {},
		timeout=REQUEST_TIMEOUT_SECONDS,
	)
	if not response.ok:
		frappe.throw(_("OpenAI refused {0}: HTTP {1}").format(path.rsplit("/", 1)[-1], response.status_code))
	return response


def get_tools(can_transfer: bool) -> list[dict]:
	"""Hand-off is offered only when somebody is in to take it (decision 6)."""
	return [TRANSFER_TOOL, MESSAGE_TOOL] if can_transfer else [MESSAGE_TOOL]


def get_accept_payload(settings, can_transfer: bool) -> dict:
	closed_note = "" if can_transfer else _(" Nobody is in to take the call, so take a message.")
	return {
		"type": "realtime",
		"model": settings.model,
		"instructions": (settings.instructions or "") + closed_note,
		"audio": {"output": {"voice": settings.voice}},
		"tools": get_tools(can_transfer),
	}


def accept_call(call_id: str, api_key: str, payload: dict):
	return post(f"calls/{call_id}/accept", api_key, payload)


def reject_call(call_id: str, api_key: str):
	return post(f"calls/{call_id}/reject", api_key, {"status_code": REJECT_STATUS_CODE})


def refer_call(call_id: str, api_key: str, target_uri: str):
	return post(f"calls/{call_id}/refer", api_key, {"target_uri": target_uri})


def get_cost(usage: dict, settings) -> float:
	"""USD for one response. Text tokens are priced like audio tokens, which can only
	overstate the spend, and the cap exists to stop overspending."""
	detail_in = usage.get("input_token_details") or {}
	detail_out = usage.get("output_token_details") or {}
	cached = detail_in.get("cached_tokens") or 0
	fresh_input = max((usage.get("input_tokens") or 0) - cached, 0)
	output = (detail_out.get("audio_tokens") or 0) + (detail_out.get("text_tokens") or 0)
	return (
		fresh_input * (settings.input_cost_per_million or 0)
		+ cached * (settings.cached_input_cost_per_million or 0)
		+ output * (settings.output_cost_per_million or 0)
	) / TOKENS_PER_UNIT


def get_socket_url(call_id: str) -> str:
	return f"{SOCKET_BASE}?call_id={call_id}"


def get_greeting_event(greeting: str) -> str:
	"""The model speaks first, with the words the POPIA notice needs."""
	instructions = _("Say this greeting, word for word, then wait: {0}").format(greeting)
	return json.dumps({"type": "response.create", "response": {"instructions": instructions}})


def get_tool_result_events(call_id: str, output: str) -> list[str]:
	item = {"type": "function_call_output", "call_id": call_id, "output": output}
	return [
		json.dumps({"type": "conversation.item.create", "item": item}),
		json.dumps({"type": "response.create"}),
	]
