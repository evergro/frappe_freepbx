import frappe
from frappe import _

OLD_DOCTYPE = "CRM Telephony Agent"
OLD_FIELDS = ("freepbx_section", "freepbx_extension", "freepbx_password")


def execute():
	names = [f"{OLD_DOCTYPE}-{fieldname}" for fieldname in OLD_FIELDS]
	if not any(frappe.db.exists("Custom Field", name) for name in names):
		return

	check_all_agents_moved()
	for name in names:
		frappe.delete_doc_if_exists("Custom Field", name)
	frappe.db.delete("__Auth", {"doctype": OLD_DOCTYPE, "fieldname": "freepbx_password"})


def check_all_agents_moved():
	users = frappe.get_all(OLD_DOCTYPE, filters={"freepbx_extension": ("is", "set")}, pluck="user")
	missing = [user for user in users if not frappe.db.exists("FreePBX Telephony Agent", {"user": user})]
	if missing:
		frappe.throw(_("These users have no FreePBX Telephony Agent yet: {0}").format(", ".join(missing)))
