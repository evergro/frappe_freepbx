import frappe

from freepbx.services.availability import DEFAULT_CODES


def execute():
	"""New fields on a Single get no stored default, so store the DND codes once. Safe to run twice."""
	for field, code in DEFAULT_CODES.items():
		if not frappe.db.get_single_value("FreePBX Settings", field):
			frappe.db.set_single_value("FreePBX Settings", field, code)
