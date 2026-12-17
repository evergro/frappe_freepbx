"""Custom number cards on the Calls workspace (spec 012). Managers only. Cards that are a plain count are Document Type or Report cards, not here."""

import frappe
from frappe import _
from frappe.utils import (
	cint,
	format_duration,
	get_datetime,
	get_first_day_of_week,
	getdate,
	nowdate,
	pretty_date,
)

from freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent import is_manager
from freepbx.services.call_stats import get_calls, get_summary

DEFAULT_CALL_BACK_DAYS = 7
SYNC_ERROR_TITLE = "FreePBX call history sync failed%"


def check_manager():
	if not is_manager(frappe.session.user):
		raise frappe.PermissionError(_("Only a FreePBX Manager can see the Calls dashboard."))


def get_call_back_days(filters) -> int:
	filters = frappe.parse_json(filters) or {}
	return cint(filters.get("days")) or DEFAULT_CALL_BACK_DAYS


def get_this_week_summary() -> dict:
	return get_summary(get_calls(get_datetime(get_first_day_of_week(getdate()))))


def format_seconds(seconds: float | None) -> str:
	return format_duration(round(seconds)) if seconds is not None else _("No calls")


def get_calls_list_card(value: str, filters: list) -> dict:
	"""A card whose number is an average: show it as text and open the calls it is taken from."""
	return {
		"value": value,
		"fieldtype": "Data",
		"route": ["List", "Call Log"],
		"route_options": {"start_time": ["Timespan", "this week"], **dict(filters)},
	}


@frappe.whitelist()
def get_average_answer_time(filters=None) -> dict:
	check_manager()
	value = format_seconds(get_this_week_summary()["average_answer_time"])
	return get_calls_list_card(value, [("type", "Incoming"), ("status", "Completed")])


@frappe.whitelist()
def get_average_talk_time(filters=None) -> dict:
	check_manager()
	return get_calls_list_card(
		format_seconds(get_this_week_summary()["average_talk_time"]), [("status", "Completed")]
	)


@frappe.whitelist()
def get_last_sync(filters=None) -> dict:
	"""How long ago the call history sync last finished a run (decision 10)."""
	check_manager()
	# get_single_value reads an empty datetime as year 1, the document keeps it empty
	settings = frappe.get_single("FreePBX Settings")
	if not settings.cdr_sync_enabled:
		value = _("Off")
	elif settings.last_cdr_sync:
		value = pretty_date(get_datetime(settings.last_cdr_sync))
	else:
		value = _("Never")
	return {"value": value, "fieldtype": "Data", "route": ["Form", "FreePBX Settings"]}


@frappe.whitelist()
def get_sync_errors_today(filters=None) -> dict:
	"""A Custom card because the Error Log is for System Managers: a Document Type card would
	vanish for a FreePBX Manager who cannot read it."""
	check_manager()
	method = ["like", SYNC_ERROR_TITLE]
	value = frappe.db.count("Error Log", {"method": method, "creation": [">=", nowdate()]})
	result = {"value": value, "fieldtype": "Int"}
	if frappe.has_permission("Error Log"):
		result.update(
			route=["List", "Error Log"], route_options={"method": method, "creation": ["Timespan", "today"]}
		)
	return result
