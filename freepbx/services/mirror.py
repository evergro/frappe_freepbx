"""Keep ERPNext Call Log and CRM Call Log in step, both ways, keyed on the call `id` (spec 007)."""

from contextlib import contextmanager
from html import unescape

import frappe
from frappe.utils import strip_html

from freepbx.services.apps import is_crm_installed, is_erpnext_installed
from freepbx.services.call_log import clean_number, save_crm_note
from freepbx.services.parties import find_parties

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
		if link.link_doctype == "Contact" and frappe.db.exists("Contact", link.link_name):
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
	with mirroring():
		if get_note_text(mirror) != (call.summary or ""):
			save_crm_note(mirror, call.summary or "")
		mirror.save(ignore_permissions=True)


def copy_to_erpnext(crm_call, method=None):
	"""CRM Call Log on_update: write its Call Log with the same id."""
	if is_mirroring() or not is_erpnext_installed():
		return
	mirror = get_mirror("Call Log", crm_call.name)
	mirror.update({field: crm_call.get(field) for field in SHARED_FIELDS})
	mirror.update(
		{
			"status": "Queued" if crm_call.status == "Initiated" else crm_call.status,
			"from": crm_call.get("from"),
			"to": crm_call.to,
			"employee_user_id": crm_call.get(get_owner_field(crm_call)),
			"summary": get_note_text(crm_call),
		}
	)
	if mirror.is_new():
		# Frappe keeps these only inside a patch, so the backfill keeps the call's own dates.
		mirror.creation, mirror.owner = crm_call.creation, crm_call.owner
		link_erpnext_parties(mirror, crm_call)
	copy_contact_links(crm_call, mirror)
	with mirroring():
		mirror.save(ignore_permissions=True)


def delete_copy(call, method=None):
	"""on_trash on both logs, after `prevent_delete`: only Administrator gets here. A call is one
	call on both sides, so its copy goes too."""
	other = "CRM Call Log" if call.doctype == "Call Log" else "Call Log"
	installed = is_crm_installed() if other == "CRM Call Log" else is_erpnext_installed()
	if is_mirroring() or not installed or not frappe.db.exists(other, call.name):
		return
	with mirroring():
		frappe.delete_doc(other, call.name, ignore_permissions=True, force=True)


def copy_note_to_erpnext(note, method=None):
	"""FCRM Note on_update: a call note edited in CRM changes the Call Log's summary."""
	if is_mirroring() or not is_erpnext_installed():
		return
	call_ids = set(frappe.get_all("CRM Call Log", filters={"note": note.name}, pluck="name"))
	call_ids.update(
		frappe.get_all(
			"Dynamic Link",
			filters={"parenttype": "CRM Call Log", "link_doctype": "FCRM Note", "link_name": note.name},
			pluck="parent",
		)
	)
	for call_id in call_ids:
		copy_to_erpnext(frappe.get_doc("CRM Call Log", call_id))


def link_erpnext_parties(call_log, crm_call):
	"""CRM Lead and ERPNext Lead are different records, so the person is found again by number.
	A deal also links the Customer that CRM's ERPNext sync made for it."""
	for party in find_parties(get_remote_number(crm_call)):
		add_link(call_log, party["doctype"], party["name"])
	for deal in get_deals(crm_call):
		if customer := get_deal_customer(deal):
			add_link(call_log, "Customer", customer)


def get_deals(crm_call) -> list[str]:
	deals = [link.link_name for link in crm_call.links if link.link_doctype == "CRM Deal"]
	if crm_call.reference_doctype == "CRM Deal" and crm_call.reference_docname:
		deals.append(crm_call.reference_docname)
	return deals


def get_deal_customer(deal: str) -> str | None:
	"""CRM keeps the deal's Customer only while its ERPNext sync runs on this site, and adds
	the fields that hold it only then."""
	settings = frappe.db.get_value(
		"ERPNext CRM Settings", None, ["enabled", "is_erpnext_in_different_site"], as_dict=True
	)
	if not settings.enabled or settings.is_erpnext_in_different_site:
		return None
	from crm.fcrm.doctype.erpnext_crm_settings.erpnext_crm_settings import get_local_customer

	return get_local_customer(deal)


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


def find_crm_party(number: str) -> dict | None:
	"""The CRM Lead or Deal with this number, else its Contact, the way CRM's own Twilio
	integration finds who a call is with. `title` is the person's name, for the phone card."""
	from crm.integrations.api import get_contact_by_phone_number

	try:
		contact = get_contact_by_phone_number(number)
	except Exception:
		frappe.log_error(title="FreePBX: contact lookup failed")
		return None
	if not contact.get("name"):
		return None
	title = contact.get("full_name") or contact.get("name")
	for doctype, key in (("CRM Lead", "lead"), ("CRM Deal", "deal")):
		if contact.get(key):
			return {"doctype": doctype, "name": contact.get(key), "title": title}
	return {"doctype": "Contact", "name": contact.get("name"), "title": title}


def get_crm_reference(number: str) -> tuple[str, str] | None:
	party = find_crm_party(number)
	return (party["doctype"], party["name"]) if party else None


def link_crm_reference(crm_call, number: str):
	"""CRM's activity lists a call by `reference_docname` and by a `links` row, so the
	reference is set only once, on `reference_docname`, or the call would show twice."""
	if reference := get_crm_reference(number):
		crm_call.reference_doctype, crm_call.reference_docname = reference
