import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

from freepbx.services.apps import is_crm_installed, is_erpnext_installed

MEDIUM = "FreePBX"


def after_install():
	after_migrate()


def after_migrate():
	setup_crm()
	setup_erpnext()


def setup_erpnext():
	"""The Calls tab, and read on Call Log for agents. Idempotent."""
	if not is_erpnext_installed():
		return

	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
	from frappe.permissions import add_permission

	from freepbx.services.calls_tab import get_calls_tab_fields

	create_custom_fields(get_calls_tab_fields(), ignore_validate=True)

	if not frappe.db.exists(
		"Custom DocPerm", {"parent": "Call Log", "role": "FreePBX Agent", "permlevel": 0}
	):
		add_permission("Call Log", "FreePBX Agent")


def setup_crm():
	"""Idempotent: safe to run on every migrate."""
	if not is_crm_installed():
		return

	add_select_option("CRM Telephony Agent", "default_medium", MEDIUM)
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
