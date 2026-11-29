"""Keep ERPNext Call Log and CRM Call Log in step, both ways, keyed on the call `id` (spec 007)."""

from contextlib import contextmanager
from html import unescape

import frappe
from frappe.utils import strip_html

from freepbx.services.apps import is_crm_installed
from freepbx.services.call_log import clean_number, save_crm_note

SHARED_FIELDS = ("type", "duration", "start_time", "end_time", "recording_url", "medium")


def is_mirroring() -> bool:
	return bool(frappe.flags.get("freepbx_mirroring"))


@contextmanager
def mirroring():
	"""Saves made inside are copies, so their own doc events must not copy them back."""
	frappe.flags.freepbx_mirroring = True
	try:
		yield
	finally:
		frappe.flags.freepbx_mirroring = False


def get_mirror(doctype: str, call_id: str):
	if frappe.db.exists(doctype, call_id):
		return frappe.get_doc(doctype, call_id)
	mirror = frappe.new_doc(doctype)
	mirror.id = call_id
	return mirror


def get_remote_number(call) -> str:
	return call.to if call.type == "Outgoing" else call.get("from")


def get_owner_field(call) -> str:
	return "caller" if call.type == "Outgoing" else "receiver"


def add_link(doc, doctype: str, name: str):
	if not any(link.link_doctype == doctype and link.link_name == name for link in doc.links):
		doc.append("links", {"link_doctype": doctype, "link_name": name})


def copy_contact_links(source, target):
	"""Contact is shared by ERPNext and CRM, so the same record links on both sides."""
	for link in source.links:
		if link.link_doctype == "Contact":
			add_link(target, "Contact", link.link_name)


def copy_to_crm(call, method=None):
	"""Call Log on_update: write its CRM Call Log with the same id."""
	if is_mirroring() or not is_crm_installed():
		return
	mirror = get_mirror("CRM Call Log", call.name)
	mirror.update({field: call.get(field) for field in SHARED_FIELDS})
	mirror.update(
		{
			"status": "Initiated" if call.status == "Queued" else call.status,
			"from": clean_number(call.get("from")),
			"to": clean_number(call.to),
			get_owner_field(call): call.employee_user_id,
		}
	)
	if mirror.is_new():
		link_crm_reference(mirror, get_remote_number(call))
		if is_freepbx_call(call):
			mirror.telephony_medium = "FreePBX"
	copy_contact_links(call, mirror)
	if get_note_text(mirror) != (call.summary or ""):
		save_crm_note(mirror, call.summary or "")
	with mirroring():
		mirror.save(ignore_permissions=True)


def is_freepbx_call(call) -> bool:
	"""Our calls are made on an extension that belongs to a FreePBX Telephony Agent."""
	return bool(call.medium) and frappe.db.exists("FreePBX Telephony Agent", {"extension": call.medium})


def get_note_text(crm_call) -> str:
	"""The call's notes as plain text: its `note`, else the last FCRM Note CRM linked to it."""
	note = crm_call.get("note")
	if not note:
		notes = [link.link_name for link in crm_call.links if link.link_doctype == "FCRM Note"]
		note = notes[-1] if notes else None
	content = frappe.db.get_value("FCRM Note", note, "content") if note else ""
	return unescape(strip_html(content or "")).strip()


def get_crm_reference(number: str) -> tuple[str, str] | None:
	"""The CRM Lead or Deal with this number, else its Contact, the way CRM's own Twilio
	integration finds who a call is with."""
	from crm.integrations.api import get_contact_by_phone_number

	try:
		contact = get_contact_by_phone_number(number)
	except Exception:
		frappe.log_error(title="FreePBX: contact lookup failed")
		return None
	if not contact.get("name"):
		return None
	if contact.get("lead"):
		return "CRM Lead", contact.get("lead")
	if contact.get("deal"):
		return "CRM Deal", contact.get("deal")
	return "Contact", contact.get("name")


def link_crm_reference(crm_call, number: str):
	"""CRM's activity lists a call by `reference_docname` and by a `links` row, so the
	reference is set only once, on `reference_docname`, or the call would show twice."""
	if reference := get_crm_reference(number):
		crm_call.reference_doctype, crm_call.reference_docname = reference
