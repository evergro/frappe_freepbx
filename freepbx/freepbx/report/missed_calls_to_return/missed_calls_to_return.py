# Copyright (c) 2026, Evergro Digital and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import add_days, get_datetime, nowdate

from freepbx.api.dashboard import check_manager, get_call_back_days
from freepbx.services.call_stats import get_calls_to_return


def execute(filters=None):
	"""Numbers that missed us and were not called back, newest first (spec 012 decision 6)."""
	check_manager()
	days = get_call_back_days(filters)
	rows = get_calls_to_return(get_datetime(add_days(nowdate(), -days)))
	add_links(rows)
	for row in rows:
		row["waiting"] = 1
	return get_columns(), rows


def add_links(rows: list[dict]):
	"""The person each number belongs to, from its last missed call."""
	links = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Call Log", "parent": ["in", [row["call"] for row in rows] or [""]]},
		fields=["parent", "link_doctype", "link_name"],
		order_by="idx asc",
	)
	first_link = {}
	for link in links:
		first_link.setdefault(link.parent, link)
	for row in rows:
		link = first_link.get(row["call"]) or {}
		row.update(link_doctype=link.get("link_doctype"), link_name=link.get("link_name"))


def get_columns() -> list[dict]:
	return [
		# One per row, so the Not called back card can sum it into a count of numbers
		{"fieldname": "waiting", "label": _("Waiting"), "fieldtype": "Int", "width": 80, "hidden": 1},
		{"fieldname": "number", "label": _("Number"), "fieldtype": "Data", "width": 140},
		{
			"fieldname": "link_doctype",
			"label": _("Type"),
			"fieldtype": "Link",
			"options": "DocType",
			"width": 110,
		},
		{
			"fieldname": "link_name",
			"label": _("Who"),
			"fieldtype": "Dynamic Link",
			"options": "link_doctype",
			"width": 200,
		},
		{"fieldname": "missed_calls", "label": _("Missed Calls"), "fieldtype": "Int", "width": 110},
		{"fieldname": "last_missed", "label": _("Last Missed"), "fieldtype": "Datetime", "width": 170},
		{"fieldname": "user", "label": _("Rang"), "fieldtype": "Link", "options": "User", "width": 200},
		{
			"fieldname": "call",
			"label": _("Last Call"),
			"fieldtype": "Link",
			"options": "Call Log",
			"width": 200,
		},
	]
