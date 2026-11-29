import frappe
from frappe import _
from frappe.query_builder.functions import Coalesce
from pypika.terms import Criterion

from freepbx.services.call_log import MANAGER_ROLE

CALLS_TAB_DOCTYPES = ("Customer", "Supplier", "Lead", "Contact")
CALL_FIELDS = (
	"name",
	"type",
	"status",
	"duration",
	"start_time",
	"from",
	"to",
	"employee_user_id",
	"type_of_call",
	"recording_url",
)


def get_calls_tab_fields() -> dict:
	"""The Calls tab, last on each form. A v15 form cannot add a tab from JS, so it is a field."""
	return {
		doctype: [
			{
				"fieldname": "custom_calls_tab",
				"label": "Calls",
				"fieldtype": "Tab Break",
				"insert_after": get_last_fieldname(doctype),
				"depends_on": "eval:!doc.__islocal",
			},
			{
				"fieldname": "custom_calls_html",
				"label": "Calls",
				"fieldtype": "HTML",
				"insert_after": "custom_calls_tab",
			},
		]
		for doctype in CALLS_TAB_DOCTYPES
	}


def get_last_fieldname(doctype: str) -> str:
	fields = [
		field.fieldname
		for field in frappe.get_meta(doctype).fields
		if not field.fieldname.startswith("custom_calls")
	]
	return fields[-1]


def get_calls(doctype: str, name: str, limit: int = 20, start: int = 0) -> list[dict]:
	"""Calls linked to the record or to its Contacts, newest first."""
	if doctype not in CALLS_TAB_DOCTYPES:
		frappe.throw(_("Calls are not shown for {0}").format(doctype))
	if not frappe.has_permission(doctype, "read", name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	call = frappe.qb.DocType("Call Log")
	link = frappe.qb.DocType("Dynamic Link")
	rows = (
		frappe.qb.from_(call)
		.join(link)
		.on((link.parent == call.name) & (link.parenttype == "Call Log"))
		.select(*[call[field] for field in CALL_FIELDS])
		.distinct()
		.where(get_link_condition(link, doctype, name))
		.orderby(Coalesce(call.start_time, call.creation), order=frappe.qb.desc)
		.limit(min(int(limit), 100))
		.offset(int(start))
		.run(as_dict=True)
	)
	add_user_names(rows)
	hide_recordings(rows)
	return rows


def get_link_condition(link, doctype: str, name: str):
	conditions = [(link.link_doctype == doctype) & (link.link_name == name)]
	contacts = get_contacts(doctype, name)
	if contacts:
		conditions.append((link.link_doctype == "Contact") & link.link_name.isin(contacts))
	return Criterion.any(conditions)


def get_contacts(doctype: str, name: str) -> list[str]:
	if doctype == "Contact":
		return []
	return frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Contact", "link_doctype": doctype, "link_name": name},
		pluck="parent",
	)


def add_user_names(rows: list[dict]):
	users = {row.employee_user_id for row in rows if row.employee_user_id}
	names = (
		dict(
			frappe.get_all(
				"User", filters={"name": ("in", users)}, fields=["name", "full_name"], as_list=True
			)
		)
		if users
		else {}
	)
	for row in rows:
		row.user_name = names.get(row.employee_user_id) or row.employee_user_id


def hide_recordings(rows: list[dict]):
	"""Everyone who can open the record sees its calls, but only the user on a call and a
	FreePBX Manager may play its recording (spec 009 decision 8c)."""
	if MANAGER_ROLE in frappe.get_roles():
		return
	for row in rows:
		if row.employee_user_id != frappe.session.user:
			row.recording_url = None
