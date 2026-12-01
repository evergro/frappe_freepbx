"""A message the AI took for the team (spec 013 Phase 3)."""

import frappe
from frappe import _

from freepbx.services.classification import ask_to_classify, get_call_user


def save_message(call_log: str, arguments: dict):
	"""A ToDo for the person who owns the call (the fallback user for a new number), and the
	classify question when nobody matches the number (spec 010)."""
	call = frappe.get_doc("Call Log", call_log)
	user = get_call_user(call)
	lines = [
		_("Message from the AI receptionist"),
		_("Name: {0}").format(arguments.get("caller_name") or _("not given")),
		_("Address: {0}").format(arguments.get("address") or _("not given")),
		_("Needs: {0}").format(arguments.get("need") or ""),
		_("Call back on: {0}").format(arguments.get("callback_number") or call.get("from")),
	]
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": user,
			"description": "<br>".join(frappe.utils.escape_html(line) for line in lines),
			"reference_type": "Call Log",
			"reference_name": call_log,
		}
	).insert(ignore_permissions=True)
	ask_to_classify(call)
