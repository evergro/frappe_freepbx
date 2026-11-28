import frappe


def boot_session(bootinfo):
	"""Tell Desk whether to load the phone, so users without an extension pay no request."""
	bootinfo.freepbx_has_phone = bool(
		frappe.db.get_single_value("FreePBX Settings", "enabled")
		and frappe.db.exists("FreePBX Telephony Agent", {"user": frappe.session.user, "enabled": 1})
	)
