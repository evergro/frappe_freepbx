import frappe
from frappe import _
from frappe.utils import escape_html, getdate

from freepbx.services.parties import PARTY_ORDER

CRM_REFERENCES = ("CRM Lead", "CRM Deal")


def add_task(call, user: str, title: str, due_date: str | None = None) -> dict:
	"""A task for the user from a call: a ToDo next to a Call Log, a CRM Task next to a
	CRM Call Log (spec 004 decision 6)."""
	title = (title or "").strip()
	if not title:
		frappe.throw(_("Write what the task is."))
	due_date = getdate(due_date) if due_date else None
	if call.doctype == "Call Log":
		return add_todo(call, user, title, due_date)
	return add_crm_task(call, user, title, due_date)


def get_reference(call) -> tuple[str, str]:
	"""The person the call matched, the Customer, Supplier or Lead before their Contact,
	or the call itself when nobody matched."""
	links = [link for link in call.get("links") or [] if link.link_doctype in PARTY_ORDER]
	links.sort(key=lambda link: PARTY_ORDER.index(link.link_doctype))
	if links:
		return links[0].link_doctype, links[0].link_name
	return call.doctype, call.name


def add_todo(call, user: str, title: str, due_date) -> dict:
	doctype, name = get_reference(call)
	todo = frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": user,
			"assigned_by": user,
			"description": escape_html(title),
			"date": due_date,
			"reference_type": doctype,
			"reference_name": name,
		}
	).insert(ignore_permissions=True)
	return {"doctype": "ToDo", "name": todo.name, "reference_title": get_title(doctype, name)}


def add_crm_task(call, user: str, title: str, due_date) -> dict:
	# CRM assigns the task as the session user, so a user without CRM Task rights would fail
	# half way through; refuse up front with a clear error.
	frappe.has_permission("CRM Task", "create", throw=True)
	doctype = call.get("reference_doctype")
	name = call.get("reference_docname") if doctype in CRM_REFERENCES else None
	task = frappe.get_doc(
		{
			"doctype": "CRM Task",
			"title": title,
			"assigned_to": user,
			"status": "Todo",
			"due_date": due_date,
			"reference_doctype": doctype if name else None,
			"reference_docname": name,
		}
	).insert(ignore_permissions=True)
	return {
		"doctype": "CRM Task",
		"name": task.name,
		"reference_title": get_title(doctype, name) if name else None,
	}


def get_title(doctype: str, name: str) -> str | None:
	"""The name staff know the record by. A task on an unmatched call has no person to name."""
	if doctype in ("Call Log", "CRM Call Log"):
		return None
	title_field = frappe.get_meta(doctype).title_field or "name"
	return frappe.db.get_value(doctype, name, title_field) or name
