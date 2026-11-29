import frappe
from frappe import _

from freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent import get_session_agent
from freepbx.services import call_log, calls_tab, recent_calls, tasks
from freepbx.services.numbers import get_match_digits
from freepbx.services.parties import find_parties

CRM_CALL_LOG = "CRM Call Log"


def _require_agent():
	agent = get_session_agent()
	if not agent:
		frappe.throw(_("No FreePBX extension is set for your user."), frappe.PermissionError)
	return agent


@frappe.whitelist(methods=["POST"])
def start_call(number: str, direction: str) -> dict:
	"""Create the call record for a call that is starting, linked to whoever has the number."""
	call = call_log.start_call(_require_agent(), number, direction)
	parties = find_parties(number)
	if call.doctype == "Call Log":
		call_log.link_parties(call, parties)
	call.insert(ignore_permissions=True)
	return {"name": call.name, **call_log.get_caller(parties), "match_digits": get_match_digits()}


@frappe.whitelist(methods=["POST"])
def update_call(call_id: str, status: str) -> dict:
	"""Move a call forward: Ringing, In Progress, then a final status."""
	call = call_log.get_call_for_user(call_id, frappe.session.user)
	return call_log.advance_call(call, status)


@frappe.whitelist(methods=["POST"])
def save_wrap_up(call_id: str, notes: str = "", outcome: str | None = None) -> dict:
	"""Notes and outcome for a call the user was on."""
	call = call_log.get_call_for_user(call_id, frappe.session.user)
	return call_log.save_wrap_up(call, notes, outcome)


@frappe.whitelist(methods=["POST"])
def add_task(call_id: str, title: str, due_date: str | None = None) -> dict:
	"""A task for the user from a call they were on, linked to the person they spoke to."""
	call = call_log.get_call_for_user(call_id, frappe.session.user)
	return tasks.add_task(call, frappe.session.user, title, due_date)


@frappe.whitelist(methods=["POST"])
def create_call_log(number: str, direction: str) -> str:
	"""The CRM fork's method: always a CRM Call Log, linked to its CRM lead or deal."""
	call = call_log.start_call(_require_agent(), number, direction, doctype=CRM_CALL_LOG)
	_link_reference(call, call.to if direction == "Outgoing" else call.get("from"))
	call.insert(ignore_permissions=True)
	return call.name


@frappe.whitelist(methods=["POST"])
def update_call_log(call_id: str, status: str) -> dict:
	"""The CRM fork's method for a CRM Call Log."""
	call = call_log.get_call_for_user(call_id, frappe.session.user, doctype=CRM_CALL_LOG)
	return call_log.advance_call(call, status)


def _link_reference(call, number: str):
	"""Link the call to the matching Contact, Lead or Deal, like the Twilio integration does."""
	from crm.integrations.api import get_contact_by_phone_number

	try:
		contact = get_contact_by_phone_number(number)
	except Exception:
		frappe.log_error(title="FreePBX: contact lookup failed")
		return

	if not contact.get("name"):
		return

	doctype, docname = "Contact", contact.get("name")
	if contact.get("lead"):
		doctype, docname = "CRM Lead", contact.get("lead")
	elif contact.get("deal"):
		doctype, docname = "CRM Deal", contact.get("deal")
	call.link_with_reference_doc(doctype, docname)


@frappe.whitelist(methods=["GET"])
def get_calls(doctype: str, name: str, limit: int = 20, start: int = 0) -> list[dict]:
	"""Calls for the Calls tab. Everyone who can read the record sees its calls."""
	return calls_tab.get_calls(doctype, name, limit, start)


@frappe.whitelist(methods=["GET"])
def get_my_recent_calls(limit: int = 5) -> list[dict]:
	"""The session user's own latest calls, for the phone panel."""
	return recent_calls.get_recent_calls(frappe.session.user, limit)
