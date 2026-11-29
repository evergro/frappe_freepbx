"""Call logs are the call history: never deleted, and the facts of a call never edited by hand
(spec 009 decision 11). Only this app changes the facts, from the phone or from the PBX's CDR.
Notes, outcome and links stay editable, because wrap-up and classifying a number change them."""

from contextlib import contextmanager

import frappe
from frappe import _
from frappe.utils import cint, get_datetime

CALL_FACTS = (
	"id",
	"type",
	"from",
	"to",
	"medium",
	"start_time",
	"end_time",
	"duration",
	"status",
	"recording_url",
)
OWNER_FIELDS = {"Call Log": ("employee_user_id",), "CRM Call Log": ("caller", "receiver")}
# Server-side maintenance (tests, demo data, a data fix in the console) runs as Administrator
MAINTENANCE_USER = "Administrator"


@contextmanager
def app_write():
	"""The app itself is changing a call's facts: the phone moved it on, or the CDR filled it in."""
	previous = frappe.flags.freepbx_call_write
	frappe.flags.freepbx_call_write = True
	try:
		yield
	finally:
		frappe.flags.freepbx_call_write = previous


def is_app_write() -> bool:
	return bool(frappe.flags.freepbx_call_write or frappe.flags.freepbx_mirroring)


def protect_call_facts(call, method=None):
	"""validate on Call Log and CRM Call Log."""
	if call.is_new() or is_app_write() or not is_ours(call):
		return
	previous = call.get_doc_before_save()
	if not previous:
		return
	changed = [field for field in get_protected_fields(call) if has_changed(call, previous, field)]
	if changed:
		labels = ", ".join(_(call.meta.get_label(field)) for field in changed)
		frappe.throw(
			_("A call log is the record of a call, so {0} can't be changed.").format(labels),
			frappe.PermissionError,
		)


def prevent_delete(call, method=None):
	"""on_trash on Call Log and CRM Call Log."""
	if frappe.session.user != MAINTENANCE_USER:
		frappe.throw(_("A call log is the record of a call and can't be deleted."), frappe.PermissionError)


def is_ours(call) -> bool:
	"""CRM's other providers, such as Twilio, update their own CRM Call Logs."""
	return call.doctype == "Call Log" or call.get("telephony_medium") == "FreePBX"


def get_protected_fields(call) -> tuple:
	return CALL_FACTS + OWNER_FIELDS.get(call.doctype, ())


def has_changed(call, previous, field: str) -> bool:
	"""Compared by value: a form sends times as text, the database gives them back as datetimes."""
	new, old = call.get(field), previous.get(field)
	fieldtype = call.meta.get_field(field).fieldtype if call.meta.get_field(field) else "Data"
	if fieldtype == "Datetime":
		return (get_datetime(new) if new else None) != (get_datetime(old) if old else None)
	if fieldtype in ("Int", "Duration", "Float"):
		return cint(new) != cint(old)
	return (new or "") != (old or "")
