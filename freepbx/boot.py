import frappe


def boot_session(bootinfo):
	"""Tell Desk whether to load the phone, so users without an extension pay no request."""
	settings = frappe.get_cached_doc("FreePBX Settings")
	bootinfo.freepbx_has_phone = bool(
		settings.enabled
		and frappe.db.exists("FreePBX Telephony Agent", {"user": frappe.session.user, "enabled": 1})
	)
	bootinfo.freepbx_confirm_before_calling = bool(settings.confirm_before_calling)
