import frappe

from freepbx.services.apps import is_crm_installed, is_erpnext_installed
from freepbx.services.mirror import copy_to_erpnext


def execute():
	"""Copy each CRM Call Log that has no Call Log with its id (spec 007 decision 8). It only
	creates the missing ones, so it is safe to run twice."""
	if not (is_erpnext_installed() and is_crm_installed()):
		return
	existing = set(frappe.get_all("Call Log", pluck="name"))
	for name in frappe.get_all("CRM Call Log", pluck="name", order_by="creation asc"):
		if name not in existing:
			copy_to_erpnext(frappe.get_doc("CRM Call Log", name))
