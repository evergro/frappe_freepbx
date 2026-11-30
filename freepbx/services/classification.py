"""Ask the user on a call to classify a number that matches nobody (spec 010)."""

import frappe
from frappe import _

from freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent import is_manager
from freepbx.services.mirror import get_owner_field, get_remote_number
from freepbx.services.numbers import get_match_digits, get_match_key

CLASSIFICATION = "FreePBX Call Classification"
PERSON_DOCTYPES = ("Contact", "Lead", "Customer", "Supplier", "CRM Lead", "CRM Deal")


def ask_to_classify(call) -> str | None:
	"""For a call that ended with nobody on the other end: the classification the user should
	answer now, or None. Ten calls from one number ask once, and a disregarded number never
	asks again. A withheld number is never asked about (decision 7a)."""
	if has_person(call):
		return None
	number = get_remote_number(call)
	key = get_match_key(number)
	if len(key) < get_match_digits():
		return None
	classification = get_or_create(key, number, get_call_user(call))
	if classification.status == "Disregarded":
		return None
	link_to_classification(call, classification.name)
	return classification.name if classification.status == "Open" else None


def has_person(call) -> bool:
	if call.get("reference_docname"):
		return True
	return any(link.link_doctype in PERSON_DOCTYPES for link in call.get("links") or [])


def get_call_user(call) -> str:
	if call.doctype == "Call Log":
		user = call.employee_user_id
	else:
		user = call.get(get_owner_field(call))
	return user or frappe.db.get_single_value("FreePBX Settings", "fallback_user") or "Administrator"


def get_or_create(key: str, number: str, user: str):
	if frappe.db.exists(CLASSIFICATION, key):
		return frappe.get_doc(CLASSIFICATION, key)
	classification = frappe.get_doc(
		{"doctype": CLASSIFICATION, "number": key, "display_number": number, "user": user}
	).insert(ignore_permissions=True)
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": user,
			"description": _("Classify this number: {0}").format(number),
			"reference_type": CLASSIFICATION,
			"reference_name": classification.name,
		}
	).insert(ignore_permissions=True)
	return classification


def link_to_classification(call, name: str):
	"""Until the number is classified, its calls link to the classification (data-model.md)."""
	if any(link.link_doctype == CLASSIFICATION and link.link_name == name for link in call.links):
		return
	call.append("links", {"link_doctype": CLASSIFICATION, "link_name": name})
	call.save(ignore_permissions=True)


def get_classification_for_user(name: str, user: str):
	classification = frappe.get_doc(CLASSIFICATION, name)
	if classification.user != user and not is_manager(user):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return classification


def disregard(classification) -> dict:
	"""A wrong number or a sales call to us: never asked about again, calls stay logged."""
	if classification.status != "Open":
		frappe.throw(_("This number is already {0}.").format(_(classification.status).lower()))
	classification.status = "Disregarded"
	classification.save(ignore_permissions=True)
	close_todos(classification.name)
	return {"name": classification.name, "status": classification.status}


def close_todos(name: str):
	for todo in frappe.get_all(
		"ToDo",
		filters={"reference_type": CLASSIFICATION, "reference_name": name, "status": "Open"},
		pluck="name",
	):
		frappe.db.set_value("ToDo", todo, "status", "Closed")
