"""AI receptionist (spec 013): the webhook signature, whether to answer, and the call record.

Answering and rejecting go to OpenAI through `openai_realtime`; the call itself runs in `ai_call_session`."""

import base64
import binascii
import hashlib
import hmac
import re
import time

import frappe
from frappe.utils import flt, get_first_day, now_datetime, nowdate

from freepbx.services import openai_realtime as openai
from freepbx.services.apps import is_erpnext_installed
from freepbx.services.call_history import app_write
from freepbx.services.call_log import clean_number, link_call

SETTINGS = "AI Receptionist Settings"
SERVICE = "OpenAI Realtime"
CALL_PREFIX = "ai-"
MEDIUM = "AI receptionist"
# OpenAI's SDK allows five minutes between the signed time and now
TOLERANCE_SECONDS = 5 * 60
INCOMING_EVENTS = ("realtime.call.incoming", "live.transport.incoming")
ROUTE_HEADER = "X-Evergro-Route"
ROUTE_FIELDS = {"after-hours": "answer_after_hours", "overflow": "answer_overflow"}


def is_signature_valid(
	secret: str, webhook_id: str, timestamp: str, signatures: str, body: bytes, now: float | None = None
) -> bool:
	"""Standard Webhooks: `v1,` + base64 HMAC-SHA256 of `id.timestamp.body`, keyed by the
	base64 part of `whsec_…`. Several signatures may be sent, separated by spaces."""
	if not (secret and webhook_id and timestamp and signatures):
		return False
	try:
		key = base64.b64decode(secret.removeprefix("whsec_"), validate=True)
		sent_at = int(timestamp)
	except (binascii.Error, ValueError):
		return False
	if abs((now or time.time()) - sent_at) > TOLERANCE_SECONDS:
		return False
	signed = f"{webhook_id}.{timestamp}.".encode() + body
	expected = base64.b64encode(hmac.new(key, signed, hashlib.sha256).digest()).decode()
	given = [part.removeprefix("v1,") for part in signatures.split() if part.startswith("v1,")]
	return any(hmac.compare_digest(expected, signature) for signature in given)


def get_spent_this_month() -> float:
	"""Read from the calls each time, so there is no running total to drift (decision 9)."""
	if not is_erpnext_installed():
		return 0.0
	rows = frappe.get_all(
		"Call Log",
		filters={"id": ["like", CALL_PREFIX + "%"], "start_time": [">=", get_first_day(nowdate())]},
		fields=["sum(custom_ai_cost) as spent"],
	)
	return flt(rows[0].spent if rows else 0)


def get_answer_decision(settings, route: str) -> tuple[bool, str]:
	"""Whether the assistant takes the call, and if not, why (decisions 2, 9 and 10)."""
	if not settings.enabled:
		return False, "switched off"
	if not settings.get_password("openai_api_key", raise_exception=False):
		return False, "no API key"
	cap = flt(settings.monthly_spending_cap)
	if cap <= 0 or get_spent_this_month() >= cap:
		return False, "spending cap reached"
	if not (settings.answer_every_call or settings.get(ROUTE_FIELDS.get(route, ""))):
		return False, f"route {route or 'none'} is not ticked"
	return True, "answer"


def get_header(sip_headers: list, name: str) -> str:
	"""The SIP headers come from the caller's side, so they are only used as data."""
	for header in sip_headers or []:
		if str(header.get("name", "")).lower() == name.lower():
			return str(header.get("value") or "")
	return ""


def get_sip_number(header: str) -> str:
	"""`"Name" <sip:+27825550142@host>;tag=x` gives `+27825550142`."""
	match = re.search(r"sips?:([^@;>]+)", header or "")
	return match.group(1) if match else ""


def get_call(call_id: str, sip_headers: list):
	"""The Call Log for an AI call, made once. A repeated event finds the same record."""
	if not is_erpnext_installed():
		return None
	name = CALL_PREFIX + call_id
	if frappe.db.exists("Call Log", name):
		return frappe.get_doc("Call Log", name)
	number = get_sip_number(get_header(sip_headers, "From"))
	call = frappe.get_doc(
		{
			"doctype": "Call Log",
			"id": name,
			"type": "Incoming",
			"status": "Ringing",
			"medium": MEDIUM,
			"from": clean_number(number),
			"to": clean_number(get_sip_number(get_header(sip_headers, "To"))),
			"start_time": now_datetime(),
		}
	)
	link_call(call, number)
	with app_write():
		return call.insert(ignore_permissions=True)


def get_event_result(event: dict) -> dict:
	if event.get("type") not in INCOMING_EVENTS:
		return {"action": "ignored"}
	data = event.get("data") or {}
	call_id = str(data.get("call_id") or data.get("session_id") or "")
	if not call_id:
		return {"action": "ignored", "reason": "no call id"}
	sip_headers = data.get("sip_headers") or []
	route = get_header(sip_headers, ROUTE_HEADER)
	answer, reason = get_answer_decision(frappe.get_single(SETTINGS), route)
	# a rejected call goes back to the PBX, and the CDR sync logs it there, so only an answered one gets a Call Log
	call = get_call(call_id, sip_headers) if answer else None
	return {
		"action": "accept" if answer else "reject",
		"reason": reason,
		"call_id": call_id,
		"call_log": call.name if call else None,
		"sent_to_openai": send_decision(call_id, route, call),
	}


def send_decision(call_id: str, route: str, call) -> bool:
	"""Accept or reject the call at OpenAI. A call we cannot answer goes back to the PBX."""
	settings = frappe.get_single(SETTINGS)
	api_key = settings.get_password("openai_api_key", raise_exception=False)
	if not api_key:
		return False
	if not call:
		openai.reject_call(call_id, api_key)
		return True
	can_transfer = route != "after-hours" and bool(settings.handoff_number)
	openai.accept_call(call_id, api_key, openai.get_accept_payload(settings, can_transfer))
	frappe.enqueue(
		"freepbx.services.ai_call_session.run_session",
		queue="long",
		timeout=3600,
		call_id=call_id,
		call_log=call.name,
		route=route,
		can_transfer=can_transfer,
	)
	return True


def handle_event(webhook_id: str, event: dict) -> dict:
	"""Log one signed event once. OpenAI may deliver it twice (decision 11)."""
	if frappe.db.exists(
		"Integration Request", {"integration_request_service": SERVICE, "request_id": webhook_id}
	):
		return {"action": "duplicate"}
	result = get_event_result(event)
	frappe.get_doc(
		{
			"doctype": "Integration Request",
			"integration_request_service": SERVICE,
			"request_id": webhook_id,
			"request_description": event.get("type"),
			"is_remote_request": 1,
			"status": "Completed",
			"data": frappe.as_json(event),
			"output": frappe.as_json(result),
			"reference_doctype": "Call Log" if result.get("call_log") else None,
			"reference_docname": result.get("call_log"),
		}
	).insert(ignore_permissions=True)
	return result


def get_call_log_fields() -> dict:
	"""Two fields no standard Call Log field can hold (decision 8)."""
	return {
		"Call Log": [
			{
				"fieldname": "custom_transcript",
				"label": "Transcript",
				"fieldtype": "Long Text",
				"read_only": 1,
				"insert_after": "summary",
			},
			{
				"fieldname": "custom_ai_cost",
				"label": "AI Cost (USD)",
				"fieldtype": "Float",
				"precision": "4",
				"read_only": 1,
				"insert_after": "custom_transcript",
			},
		]
	}
