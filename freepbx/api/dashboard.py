"""Custom number cards on the Calls workspace (spec 012). Managers only. Cards that are a plain count are Document Type or Report cards, not here."""

import frappe
from frappe import _
from frappe.utils import (
	cint,
	get_datetime,
	get_first_day_of_week,
	getdate,
	now_datetime,
	nowdate,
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


def get_calls_list_card(seconds: float | None, filters: list) -> dict:
	"""A card whose number is an average in whole seconds (0 when there are no calls). Desk formats a
	Custom card's value as a number, so a text value throws in its shorten_number."""
	return {
		"value": round(seconds or 0),
		"fieldtype": "Int",
		"route": ["List", "Call Log"],
		"route_options": {"start_time": ["Timespan", "this week"], **dict(filters)},
	}


@frappe.whitelist()
def get_average_answer_time(filters=None) -> dict:
	check_manager()
	seconds = get_this_week_summary()["average_answer_time"]
	return get_calls_list_card(seconds, [("type", "Incoming"), ("status", "Completed")])


@frappe.whitelist()
def get_average_talk_time(filters=None) -> dict:
	check_manager()
	seconds = get_this_week_summary()["average_talk_time"]
	return get_calls_list_card(seconds, [("status", "Completed")])


@frappe.whitelist()
def get_last_sync(filters=None) -> dict:
	"""Whole minutes since the call history sync last finished a run (decision 10). 0 when the sync is
	off or has never run: the **Sync errors today** card and FreePBX Settings say which."""
	check_manager()
	# get_single_value reads an empty datetime as year 1, the document keeps it empty
	settings = frappe.get_single("FreePBX Settings")
	minutes = 0
	if settings.cdr_sync_enabled and settings.last_cdr_sync:
		minutes = max(0, int((now_datetime() - get_datetime(settings.last_cdr_sync)).total_seconds() // 60))
	return {"value": minutes, "fieldtype": "Int", "route": ["Form", "FreePBX Settings"]}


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
