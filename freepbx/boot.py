import frappe


def boot_session(bootinfo):
	"""Tell Desk whether to load the phone, so users without an extension pay no request."""
	bootinfo.freepbx_has_phone = has_phone(frappe.session.user)
	bootinfo.freepbx_confirm_before_calling = bool(
		frappe.get_cached_doc("FreePBX Settings").confirm_before_calling
	)


def has_phone(user: str) -> bool:
	"""Calling is on and the user has an enabled extension, in Desk and on /crm alike."""
	return bool(
		frappe.get_cached_doc("FreePBX Settings").enabled
		and frappe.db.exists("FreePBX Telephony Agent", {"user": user, "enabled": 1})
	)
