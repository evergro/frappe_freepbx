"""Log every call in FreePBX's CDR in Frappe, including desk phone calls (spec 009)."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import get_datetime, get_system_timezone, now_datetime

from freepbx.services.call_history import app_write
from freepbx.services.call_log import clean_number, get_call_doctype, get_owner_values, link_call
from freepbx.services.cdr.browser_calls import CDR_FIELDS, find_browser_call
from freepbx.services.cdr.legs import CallLeg, group_legs
from freepbx.services.cdr.reader import fetch_rows
from freepbx.services.classification import ask_to_classify
from freepbx.services.numbers import get_match_digits
from freepbx.services.recording import get_recording_url

OVERLAP = timedelta(minutes=10)
FIRST_SYNC_SINCE = datetime(2000, 1, 1)


def sync_calls():
	"""Scheduler entry, every 5 minutes."""
	settings = frappe.get_single("FreePBX Settings")
	if settings.cdr_sync_enabled:
		CallHistorySync(settings).run()


class CallHistorySync:
	def __init__(self, settings):
		self.settings = settings
		self.pbx_zone = ZoneInfo(settings.cdr_time_zone or "UTC")
		self.site_zone = ZoneInfo(get_system_timezone())
		self.match_digits = get_match_digits()
		self.doctype = get_call_doctype()
		self.users = dict(
			frappe.get_all("FreePBX Telephony Agent", fields=["extension", "user"], as_list=True)
		)
		self.claimed_browser_calls: set[str] = set()

	def run(self) -> bool:
		"""Write every call that ended since the last run. The first call that fails stops the
		run without moving `last_cdr_sync`, so the next run reads it again (decision 9)."""
		started = now_datetime()
		rows = [self.to_site_time(row) for row in fetch_rows(self.settings, self.since)]
		for leg in group_legs(rows, self.match_digits):
			if not self.save_leg(leg):
				return False
		frappe.db.set_single_value("FreePBX Settings", "last_cdr_sync", started)
		return True

	@property
	def since(self) -> datetime:
		if not self.settings.last_cdr_sync:
			return FIRST_SYNC_SINCE
		return self.convert(
			get_datetime(self.settings.last_cdr_sync) - OVERLAP, self.site_zone, self.pbx_zone
		)

	def to_site_time(self, row: dict) -> dict:
		return {**row, "calldate": self.convert(row["calldate"], self.pbx_zone, self.site_zone)}

	@staticmethod
	def convert(moment: datetime, source: ZoneInfo, target: ZoneInfo) -> datetime:
		return moment.replace(tzinfo=source).astimezone(target).replace(tzinfo=None)

	def save_leg(self, leg: CallLeg) -> bool:
		frappe.db.savepoint("freepbx_cdr_leg")
		try:
			self.write_call(leg)
		except Exception:
			frappe.db.rollback(save_point="freepbx_cdr_leg")
			frappe.log_error(title=f"FreePBX call history sync failed at linkedid {leg.linkedid}")
			return False
		return True

	def write_call(self, leg: CallLeg):
		if frappe.db.exists(self.doctype, leg.call_id):
			update_call(frappe.get_doc(self.doctype, leg.call_id), self.get_values(leg, leg.call_id))
			return
		browser_call = find_browser_call(self.doctype, leg, self.match_digits, self.claimed_browser_calls)
		if browser_call:
			values = self.get_values(leg, browser_call)
			cdr_values = {field: values[field] for field in CDR_FIELDS}
			update_call(frappe.get_doc(self.doctype, browser_call), cdr_values)
			return
		values = self.get_values(leg, leg.call_id)
		call = frappe.get_doc({"doctype": self.doctype, "id": leg.call_id, **values})
		link_call(call, leg.remote_number)
		call.insert(ignore_permissions=True)
		# a desk phone call from a number nobody has: its user, or the fallback user, is asked (spec 010)
		ask_to_classify(call)

	def get_values(self, leg: CallLeg, call_id: str) -> dict:
		outgoing = leg.direction == "Outgoing"
		user = self.users.get(leg.extension) or self.settings.fallback_user or "Administrator"
		# CRM Call Log only takes phone numbers, so a withheld caller is stored as 0 there
		remote = leg.remote_number if self.doctype == "Call Log" else clean_number(leg.remote_number)
		return {
			**get_owner_values(self.doctype, user, outgoing),
			"status": leg.status,
			"type": leg.direction,
			"medium": leg.extension,
			"from": leg.extension if outgoing else remote,
			"to": remote if outgoing else leg.extension,
			"start_time": leg.start_time,
			"end_time": leg.end_time,
			"duration": leg.duration,
			# an unanswered call can name a file the PBX never wrote
			"recording_url": get_recording_url(call_id, leg.recording_file) if leg.answered_row else None,
		}


def update_call(call, values: dict):
	"""Save only when something changed, so a second read of the same rows writes nothing."""
	if any(call.get(field) != value for field, value in values.items()):
		with app_write():
			call.update(values).save(ignore_permissions=True)
