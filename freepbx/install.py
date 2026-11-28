import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

from freepbx.services.apps import is_crm_installed

MEDIUM = "FreePBX"


def after_install():
	setup_crm()


def after_migrate():
	setup_crm()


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
