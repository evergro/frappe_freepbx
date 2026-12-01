"""Numbers for the Calls dashboard (spec 012): missed calls, call backs, answer and talk time."""

from datetime import datetime

import frappe
from frappe.utils import add_days, get_datetime, getdate

from freepbx.services.numbers import get_match_digits, get_match_key

MISSED_STATUSES = ("No Answer", "Canceled", "Busy", "Failed")
CALL_FIELDS = (
	"name",
	"type",
	"status",
	"from",
	"to",
	"employee_user_id",
	"start_time",
	"end_time",
	"duration",
	"creation",
	"recording_url",
)


def get_calls(since: datetime, until: datetime | None = None) -> list[dict]:
	"""Every call that started in the window, oldest first."""
	filters = [["start_time", ">=", since]]
	if until:
		filters.append(["start_time", "<", until])
	return frappe.get_all("Call Log", filters=filters, fields=CALL_FIELDS, order_by="start_time asc")


def is_missed(call: dict) -> bool:
	return call["type"] == "Incoming" and call["status"] in MISSED_STATUSES


def is_answered(call: dict) -> bool:
	return call["status"] == "Completed"


def get_remote_number(call: dict) -> str:
	return (call["from"] if call["type"] == "Incoming" else call["to"]) or ""


def get_answer_seconds(call: dict) -> float | None:
	"""How long an answered incoming call rang (decision 7). None when the record cannot tell."""
	if call["type"] != "Incoming" or not is_answered(call) or not call["start_time"]:
		return None
	if call["name"].startswith("cdr-") and call["end_time"]:
		ringing = (call["end_time"] - call["start_time"]).total_seconds() - (call["duration"] or 0)
		return max(0.0, ringing)
	if call["name"].startswith("fpbx-"):
		# the phone moves start_time to the answer, and the record was made when it rang
		return max(0.0, (call["start_time"] - call["creation"]).total_seconds())
	return None


def get_average(values: list) -> float | None:
	values = [value for value in values if value is not None]
	return sum(values) / len(values) if values else None


def get_summary(calls: list[dict]) -> dict:
	answered = [call for call in calls if is_answered(call)]
	return {
		"calls": len(calls),
		"incoming": sum(call["type"] == "Incoming" for call in calls),
		"outgoing": sum(call["type"] == "Outgoing" for call in calls),
		"answered": len(answered),
		"missed": sum(is_missed(call) for call in calls),
		"average_answer_time": get_average([get_answer_seconds(call) for call in calls]),
		"average_talk_time": get_average([call["duration"] or 0 for call in answered]),
		"talk_time": sum(call["duration"] or 0 for call in answered),
		"recordings": sum(bool(call["recording_url"]) for call in calls),
	}


def is_call_back(call: dict) -> bool:
	"""We tried the number, or they called again and someone answered (decision 6)."""
	return call["type"] == "Outgoing" or is_answered(call)


def get_calls_to_return(since: datetime) -> list[dict]:
	"""One row per number with a missed call since `since` and no call back after its last
	missed call. Withheld numbers are left out, because nobody can call them back."""
	digits = get_match_digits()
	waiting: dict[str, dict] = {}
	for call in get_calls(since):
		key = get_match_key(get_remote_number(call), digits)
		if len(key) < digits:
			continue
		if is_missed(call):
			row = waiting.setdefault(key, {"number": get_remote_number(call), "missed_calls": 0})
			row.update(missed_calls=row["missed_calls"] + 1, last_missed=call["start_time"])
			row.update(call=call["name"], user=call["employee_user_id"])
		elif is_call_back(call):
			waiting.pop(key, None)
	return sorted(waiting.values(), key=lambda row: row["last_missed"], reverse=True)


def get_calls_between(from_date, to_date) -> list[dict]:
	"""Every call from the start of `from_date` to the end of `to_date`."""
	return get_calls(get_datetime(getdate(from_date)), get_datetime(add_days(getdate(to_date), 1)))
