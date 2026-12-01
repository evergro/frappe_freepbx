import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

from freepbx.services.apps import is_crm_installed, is_erpnext_installed

MEDIUM = "FreePBX"
RECORDING_URL_LENGTH = 255


def after_install():
	after_migrate()


def after_migrate():
	setup_crm()
	setup_erpnext()


def setup_erpnext():
	"""The Calls tab, the AI call fields (spec 013), read on Call Log for agents and the manager, and the call outcomes. Idempotent."""
	if not is_erpnext_installed():
		return

	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
	from frappe.permissions import add_permission

	from freepbx.services.ai_receptionist import get_call_log_fields
	from freepbx.services.calls_tab import get_calls_tab_fields

	create_custom_fields(get_calls_tab_fields(), ignore_validate=True)
	create_custom_fields(get_call_log_fields(), ignore_validate=True)

	# the manager reads every call for the Calls dashboard (spec 012 decision 3)
	for role in ("FreePBX Agent", "FreePBX Manager"):
		if not frappe.db.exists("Custom DocPerm", {"parent": "Call Log", "role": role, "permlevel": 0}):
			add_permission("Call Log", role)

	add_call_types()
	lengthen_recording_url()


def lengthen_recording_url():
	"""A recording link names the call and the PBX file (spec 009 decision 8a), about 150
	characters, longer than a Data field's 140. A longer column, not a custom field."""
	if frappe.get_meta("Call Log").get_field("recording_url").length == RECORDING_URL_LENGTH:
		return
	make_property_setter("Call Log", "recording_url", "length", RECORDING_URL_LENGTH, "Int")
	frappe.db.updatedb("Call Log")


def add_call_types():
	"""Staff can add more outcomes in Desk; these are only the starting set."""
	from freepbx.services.call_log import DEFAULT_CALL_TYPES

	for call_type in DEFAULT_CALL_TYPES:
		if not frappe.db.exists("Telephony Call Type", call_type):
			frappe.get_doc({"doctype": "Telephony Call Type", "call_type": call_type}).insert(
				ignore_permissions=True
			)


def setup_crm():
	"""Idempotent: safe to run on every migrate."""
	if not is_crm_installed():
		return

	add_select_option("CRM Call Log", "telephony_medium", MEDIUM)


def add_select_option(doctype: str, fieldname: str, option: str):
	field = frappe.get_meta(doctype).get_field(fieldname)
	if not field:
		return

	options = (field.options or "").split("\n")
	if option in options:
		return

	options.append(option)
	make_property_setter(doctype, fieldname, "options", "\n".join(options), "Text")
