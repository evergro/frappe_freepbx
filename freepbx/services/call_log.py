import re

import frappe
from frappe import _
from frappe.utils import now_datetime, time_diff_in_seconds

from freepbx.services.apps import is_erpnext_installed
from freepbx.services.call_history import app_write
from freepbx.services.parties import find_parties

MANAGER_ROLE = "FreePBX Manager"
DIRECTIONS = ("Incoming", "Outgoing")
STATUS_RANK = {
	"Initiated": 0,
	"Queued": 0,
	"Ringing": 1,
	"In Progress": 2,
	"Completed": 3,
	"Failed": 3,
	"Busy": 3,
	"No Answer": 3,
	"Canceled": 3,
}
TERMINAL = {status for status, rank in STATUS_RANK.items() if rank == 3}
DEFAULT_CALL_TYPES = ("Quote requested", "Schedule confirmed", "Needs a call back", "No action")


def get_call_doctype() -> str:
	return "Call Log" if is_erpnext_installed() else "CRM Call Log"


def clean_number(number: str) -> str:
	"""CRM Call Log validates from/to as phone numbers, so keep only valid characters."""
	cleaned = re.sub(r"[^0-9+*#()\-. ]", "", str(number or ""))[:20].strip()
	return cleaned or "0"


def start_call(agent, number: str, direction: str, doctype: str | None = None):
	"""Create the call record for a call that is starting."""
	if direction not in DIRECTIONS:
		frappe.throw(_("Invalid call direction"))

	doctype = doctype or get_call_doctype()
	outgoing = direction == "Outgoing"
	remote = clean_number(number)
	call = frappe.get_doc(
		{
			"doctype": doctype,
			"id": "fpbx-" + frappe.generate_hash(length=12),
			"type": direction,
			"medium": agent.extension,
			"from": agent.extension if outgoing else remote,
			"to": remote if outgoing else agent.extension,
			"start_time": now_datetime(),
		}
	)
	call.update(get_owner_values(doctype, agent.user, outgoing))
	return call


def get_caller(parties: list[dict]) -> dict:
	"""Who is on the other end: the person (Contact) and the record they belong to, so staff
	see both the name and the Customer, Supplier or Lead ID."""
	contact = next((party for party in parties if party["doctype"] == "Contact"), None)
	party = next((party for party in parties if party["doctype"] != "Contact"), None)
	return {"contact": contact, "party": party}


def link_parties(call, parties: list[dict]):
	"""Link the call to everyone with this number, so it shows on each timeline."""
	for party in parties:
		call.append("links", {"link_doctype": party["doctype"], "link_name": party["name"]})


def link_call(call, number: str) -> dict:
	"""Link the call to whoever has the number and say who it is for the phone card. Without
	ERPNext the CRM Call Log points at the CRM Lead or Deal, so the call shows on its activity."""
	if call.doctype == "Call Log":
		parties = find_parties(number)
		link_parties(call, parties)
		return get_caller(parties)
	from freepbx.services.mirror import find_crm_party  # mirror imports this module

	party = find_crm_party(number)
	if not party:
		return {"contact": None, "party": None}
	call.reference_doctype, call.reference_docname = party["doctype"], party["name"]
	if party["doctype"] == "Contact":
		return {"contact": party, "party": None}
	return {"contact": None, "party": party}


def get_owner_values(doctype: str, user: str, outgoing: bool) -> dict:
	if doctype == "Call Log":
		return {"status": "Queued" if outgoing else "Ringing", "employee_user_id": user}
	return {
		"status": "Initiated" if outgoing else "Ringing",
		"telephony_medium": "FreePBX",
		"caller": user if outgoing else None,
		"receiver": None if outgoing else user,
	}


def get_call_for_user(call_id: str, user: str, doctype: str | None = None):
	"""The call record, if the user was on that call or is a FreePBX Manager."""
	call = frappe.get_doc(doctype or get_call_doctype(), call_id)
	if MANAGER_ROLE not in frappe.get_roles(user) and user not in get_call_users(call):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return call


def get_call_users(call) -> set:
	if call.doctype == "Call Log":
		return {call.employee_user_id}
	if call.get("telephony_medium") != "FreePBX":
		return set()
	return {call.caller, call.receiver}


def advance_call(call, status: str) -> dict:
	"""Move a call forward only. Times come from the server clock."""
	if status not in STATUS_RANK:
		frappe.throw(_("Invalid call status"))

	if call.status in TERMINAL or STATUS_RANK[status] <= STATUS_RANK.get(call.status, 0):
		return {"name": call.name, "status": call.status}

	now = now_datetime()
	call.status = status
	if status == "In Progress":
		call.start_time = now
	elif status in TERMINAL:
		call.end_time = now
		if status == "Completed" and call.start_time:
			call.duration = max(0, int(time_diff_in_seconds(now, call.start_time)))

	with app_write():
		call.save(ignore_permissions=True)
	return {"name": call.name, "status": call.status}


def get_call_types() -> list[str]:
	"""The outcomes staff can pick after a call. Telephony Call Type exists only with ERPNext."""
	if not is_erpnext_installed():
		return []
	return frappe.get_all(
		"Telephony Call Type", filters={"docstatus": ["<", 2]}, pluck="name", order_by="creation asc"
	)


def save_wrap_up(call, notes: str, outcome: str | None = None) -> dict:
	"""Save the notes, and the outcome when one is picked. Notes are saved again and again
	during the call, so an empty outcome keeps the one already there."""
	notes = notes or ""
	if call.doctype == "Call Log":
		call.summary = notes
		if outcome:
			call.type_of_call = outcome
	else:
		save_crm_note(call, notes)
	call.save(ignore_permissions=True)
	return {"name": call.name, "notes": notes, "outcome": call.get("type_of_call")}


def save_crm_note(call, notes: str):
	"""CRM Call Log keeps notes in an FCRM Note, the way CRM's own call notes work. The note
	points at the call's lead or deal too, so it shows on that record's Notes tab."""
	if call.note:
		frappe.db.set_value("FCRM Note", call.note, "content", notes)
	elif notes:
		note = frappe.get_doc(
			{
				"doctype": "FCRM Note",
				"title": _("Call note"),
				"content": notes,
				"reference_doctype": call.reference_doctype,
				"reference_docname": call.reference_docname,
			}
		)
		call.note = note.insert(ignore_permissions=True).name
