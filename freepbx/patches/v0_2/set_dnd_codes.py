import frappe

from freepbx.services.availability import DEFAULT_CODES

# The first version of this patch stored *76 and *77. On our FreePBX *76 toggles DND and *77
# is not a DND code, so those exact values are replaced. A code set on purpose is kept.
WRONG_CODES = {"dnd_on_code": "*76", "dnd_off_code": "*77"}


def execute():
	"""New fields on a Single get no stored default, so store the DND codes once. Safe to run twice."""
	for field, code in DEFAULT_CODES.items():
		stored = frappe.db.get_single_value("FreePBX Settings", field)
		if not stored or stored == WRONG_CODES.get(field):
			frappe.db.set_single_value("FreePBX Settings", field, code)
