"""One AI call from start to finish (spec 013 Phases 2 and 3).

`handle_event` changes a small state dict and returns what to send back, so tests need no socket.
`run_session` is the only part that opens the WebSocket."""

import json

import frappe
from frappe import _
from frappe.utils import now_datetime, time_diff_in_seconds
from websockets.sync.client import connect

from freepbx.services import openai_realtime as openai
from freepbx.services.ai_message import save_message
from freepbx.services.call_history import app_write

TRANSCRIPT_EVENTS = {
	"conversation.item.input_audio_transcription.completed": "Caller",
	"response.output_audio_transcript.done": None,
}
SESSION_TIMEOUT_SECONDS = 3600


def get_new_state(call_id: str, call_log: str, route: str, can_transfer: bool) -> dict:
	return {
		"call_id": call_id,
		"call_log": call_log,
		"route": route,
		"can_transfer": can_transfer,
		"lines": [],
		"cost": 0.0,
		"summary": "",
		"transferred": False,
	}


def handle_event(state: dict, event: dict, settings) -> list[str]:
	"""Update `state` from one event. Returns the messages to send on the socket."""
	kind = event.get("type")
	if kind in TRANSCRIPT_EVENTS and event.get("transcript"):
		speaker = TRANSCRIPT_EVENTS[kind] or settings.assistant_name
		state["lines"].append(f"{speaker}: {event['transcript'].strip()}")
	if kind != "response.done":
		return []
	response = event.get("response") or {}
	state["cost"] += openai.get_cost(response.get("usage") or {}, settings)
	replies = []
	for item in response.get("output") or []:
		if item.get("type") == "function_call":
			replies += run_tool(state, item, settings)
	return replies


def run_tool(state: dict, item: dict, settings) -> list[str]:
	"""A tool failure goes back to the model as text, so the caller is not left in silence."""
	try:
		arguments = json.loads(item.get("arguments") or "{}")
		output = TOOLS[item["name"]](state, arguments, settings)
	except Exception:
		frappe.log_error(title="AI receptionist tool failed")
		output = _("That did not work. Tell the caller we will call back.")
	return openai.get_tool_result_events(item.get("call_id"), output)


def transfer_to_person(state: dict, arguments: dict, settings) -> str:
	if not state["can_transfer"] or not settings.handoff_number:
		return _("Nobody is in to take the call. Take a message instead.")
	domain = frappe.db.get_single_value("FreePBX Settings", "pbx_domain")
	api_key = settings.get_password("openai_api_key")
	openai.refer_call(state["call_id"], api_key, f"sip:{settings.handoff_number}@{domain}")
	state["transferred"] = True
	return _("Transferred. Say goodbye.")


def take_message(state: dict, arguments: dict, settings) -> str:
	state["summary"] = arguments.get("summary") or arguments.get("need") or ""
	save_message(state["call_log"], arguments)
	return _("Message saved. Tell the caller the team will call back, then say goodbye.")


TOOLS = {"transfer_to_person": transfer_to_person, "take_message": take_message}


def save_call(state: dict):
	"""Write the end of the call to its Call Log, once."""
	call = frappe.get_doc("Call Log", state["call_log"])
	call.status = "Completed"
	call.end_time = now_datetime()
	call.duration = max(int(time_diff_in_seconds(call.end_time, call.start_time)), 0)
	call.custom_transcript = "\n".join(state["lines"])
	call.custom_ai_cost = round(state["cost"], 4)
	if state["summary"]:
		call.summary = state["summary"]
	with app_write():
		call.save(ignore_permissions=True)


def run_session(call_id: str, call_log: str, route: str, can_transfer: bool):
	"""Background job: listen to the call over the socket until it ends, then save it."""
	settings = frappe.get_single("AI Receptionist Settings")
	state = get_new_state(call_id, call_log, route, can_transfer)
	headers = {"Authorization": f"Bearer {settings.get_password('openai_api_key')}"}
	try:
		with connect(openai.get_socket_url(call_id), additional_headers=headers) as socket:
			socket.send(openai.get_greeting_event(settings.greeting))
			for message in socket:
				for reply in handle_event(state, json.loads(message), settings):
					socket.send(reply)
	finally:
		save_call(state)
