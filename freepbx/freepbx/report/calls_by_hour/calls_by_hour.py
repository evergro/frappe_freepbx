# Copyright (c) 2026, Evergro Digital and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import add_days, nowdate

from freepbx.api.dashboard import check_manager
from freepbx.services.call_stats import get_calls_between, is_answered, is_missed

DEFAULT_DAYS = 30


def execute(filters=None):
	"""Calls by the hour they started, to show the busiest hours (spec 012)."""
	check_manager()
	filters = frappe._dict(filters or {})
	from_date = filters.from_date or add_days(nowdate(), -DEFAULT_DAYS)
	rows = get_rows(get_calls_between(from_date, filters.to_date or nowdate()))
	return get_columns(), rows, None, get_chart(rows)


def get_rows(calls: list[dict]) -> list[dict]:
	rows = [
		{"hour": f"{hour:02d}:00", "incoming": 0, "outgoing": 0, "answered": 0, "missed": 0, "calls": 0}
		for hour in range(24)
	]
	for call in calls:
		row = rows[call["start_time"].hour]
		row["calls"] += 1
		row["incoming" if call["type"] == "Incoming" else "outgoing"] += 1
		row["answered"] += is_answered(call)
		row["missed"] += is_missed(call)
	return rows


def get_chart(rows: list[dict]) -> dict:
	return {
		"data": {
			"labels": [row["hour"][:2] for row in rows],
			"datasets": [
				{"name": _("Incoming"), "values": [row["incoming"] for row in rows]},
				{"name": _("Outgoing"), "values": [row["outgoing"] for row in rows]},
			],
		},
		"type": "bar",
		"barOptions": {"stacked": 1},
	}


def get_columns() -> list[dict]:
	return [
		{"fieldname": "hour", "label": _("Hour"), "fieldtype": "Data", "width": 90},
		*[
			{"fieldname": fieldname, "label": label, "fieldtype": "Int", "width": 110}
			for fieldname, label in (
				("calls", _("Calls")),
				("incoming", _("Incoming")),
				("outgoing", _("Outgoing")),
				("answered", _("Answered")),
				("missed", _("Missed")),
			)
		],
	]
