import frappe

from freepbx.boot import has_phone


@frappe.whitelist()
def is_call_integration_enabled():
	"""CRM's own answer plus a `freepbx` flag, so CRM shows its Call buttons. Only for a user
	whose phone answers them (spec 008): for anyone else CRM would send the call to Twilio."""
	from crm.integrations.api import is_call_integration_enabled as crm_default

	data = crm_default()
	data.setdefault("integrations", {})["freepbx"] = has_phone(frappe.session.user)
	return data
