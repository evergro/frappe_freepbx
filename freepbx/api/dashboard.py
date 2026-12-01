"""Custom number cards on the Calls workspace (spec 012). Managers only."""

import frappe
from frappe import _
from frappe.utils import (
	add_days,
	cint,
	format_duration,
	get_datetime,
	get_first_day_of_week,
	getdate,
	nowdate,
	pretty_date,
)

from freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent import is_manager
from freepbx.services.call_stats import get_calls, get_calls_to_return, get_summary

DEFAULT_CALL_BACK_DAYS = 7
SYNC_ERROR_TITLE = "FreePBX call history sync failed%"


def check_manager():
	if not is_manager(frappe.session.user):
		raise frappe.PermissionError(_("Only a FreePBX Manager can see the Calls dashboard."))


def get_call_back_days(filters) -> int:
	filters = frappe.parse_json(filters) or {}
	return cint(filters.get("days")) or DEFAULT_CALL_BACK_DAYS


@frappe.whitelist()
def get_missed_not_called_back(filters=None) -> dict:
	"""Numbers that missed us in the last `days` and were not called back (decision 6)."""
	check_manager()
	days = get_call_back_days(filters)
	rows = get_calls_to_return(get_datetime(add_days(nowdate(), -days)))
	return {
		"value": len(rows),
		"fieldtype": "Int",
		"route": ["query-report", "Missed Calls to Return"],
		"route_options": {"days": days},
	}


def get_this_week_summary() -> dict:
	return get_summary(get_calls(get_datetime(get_first_day_of_week(getdate()))))


def format_seconds(seconds: float | None) -> str:
	return format_duration(round(seconds)) if seconds is not None else _("No calls")


@frappe.whitelist()
def get_average_answer_time(filters=None) -> str:
	check_manager()
	return format_seconds(get_this_week_summary()["average_answer_time"])


@frappe.whitelist()
def get_average_talk_time(filters=None) -> str:
	check_manager()
	return format_seconds(get_this_week_summary()["average_talk_time"])


@frappe.whitelist()
def get_last_sync(filters=None) -> str:
	"""How long ago the call history sync last finished a run (decision 10)."""
	check_manager()
	# get_single_value reads an empty datetime as year 1, the document keeps it empty
	settings = frappe.get_single("FreePBX Settings")
	if not settings.cdr_sync_enabled:
		return _("Off")
	return pretty_date(get_datetime(settings.last_cdr_sync)) if settings.last_cdr_sync else _("Never")


@frappe.whitelist()
def get_sync_errors_today(filters=None) -> dict:
	check_manager()
	method = ["like", SYNC_ERROR_TITLE]
	value = frappe.db.count("Error Log", {"method": method, "creation": [">=", nowdate()]})
	result = {"value": value, "fieldtype": "Int"}
	if frappe.has_permission("Error Log"):
		result.update(route=["List", "Error Log"], route_options={"method": method})
	return result
