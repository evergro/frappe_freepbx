# Copyright (c) 2026, Evergro Digital and contributors
# For license information, please see license.txt

from collections import Counter

import frappe
from frappe import _
from frappe.utils import add_days, get_datetime, getdate, nowdate

from freepbx.api.dashboard import check_manager
from freepbx.services.call_stats import get_calls_between, get_calls_to_return, get_summary

# the dashboard chart passes no dates, and a calendar month is empty on the 1st
DEFAULT_DAYS = 30


def execute(filters=None):
	"""Answered, missed and talk time for each staff member in the period (spec 012)."""
	check_manager()
	filters = frappe._dict(filters or {})
	from_date = filters.from_date or add_days(nowdate(), -DEFAULT_DAYS)
	rows = get_rows(from_date, filters.to_date or nowdate())
	return get_columns(), rows, None, get_chart(rows)


def get_rows(from_date, to_date) -> list[dict]:
	calls_by_user: dict[str, list] = {}
	for call in get_calls_between(from_date, to_date):
		calls_by_user.setdefault(call["employee_user_id"] or "", []).append(call)
	waiting = Counter(row["user"] for row in get_calls_to_return(get_datetime(getdate(from_date))))
	agents = {
		agent.user: agent
		for agent in frappe.get_all("FreePBX Telephony Agent", fields=["user", "extension", "availability"])
	}
	rows = []
	for user, calls in calls_by_user.items():
		agent = agents.get(user) or {}
		rows.append(
			{
				"user": user,
				"full_name": frappe.utils.get_fullname(user) if user else _("Nobody"),
				"extension": agent.get("extension"),
				"availability": agent.get("availability"),
				**get_summary(calls),
				"not_called_back": waiting.get(user, 0),
			}
		)
	return sorted(rows, key=lambda row: row["calls"], reverse=True)


def get_chart(rows: list[dict]) -> dict:
	return {
		"data": {
			"labels": [row["full_name"] for row in rows],
			"datasets": [
				{"name": _("Answered"), "values": [row["answered"] for row in rows]},
				{"name": _("Missed"), "values": [row["missed"] for row in rows]},
			],
		},
		"type": "bar",
		"barOptions": {"stacked": 1},
	}


def column(fieldname: str, label: str, fieldtype: str = "Int", width: int = 100, **values) -> dict:
	return {"fieldname": fieldname, "label": label, "fieldtype": fieldtype, "width": width, **values}


def get_columns() -> list[dict]:
	return [
		column("user", _("User"), "Link", 220, options="User"),
		column("full_name", _("Name"), "Data", 160),
		column("extension", _("Extension"), "Data", 90),
		column("availability", _("Now"), "Data", 90),
		column("calls", _("Calls")),
		column("incoming", _("Incoming")),
		column("outgoing", _("Outgoing")),
		column("answered", _("Answered")),
		column("missed", _("Missed")),
		column("not_called_back", _("Not Called Back"), width=130),
		column("average_answer_time", _("Average Answer"), "Duration", 130),
		column("average_talk_time", _("Average Talk"), "Duration", 120),
		column("talk_time", _("Talk Time"), "Duration", 120),
		column("recordings", _("Recordings")),
	]
