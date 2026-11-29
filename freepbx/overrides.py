import frappe

from freepbx.boot import has_phone
from freepbx.services.call_log import get_call_for_user
from freepbx.services.recording import get_saved_path, stream_recording


@frappe.whitelist()
def is_call_integration_enabled():
	"""CRM's own answer plus a `freepbx` flag, so CRM shows its Call buttons. Only for a user
	whose phone answers them (spec 008): for anyone else CRM would send the call to Twilio."""
	from crm.integrations.api import is_call_integration_enabled as crm_default

	data = crm_default()
	data.setdefault("integrations", {})["freepbx"] = has_phone(frappe.session.user)
	return data


@frappe.whitelist()
def get_recording_url(call_log_name: str):
	"""CRM's recording proxy. A FreePBX call is streamed from the PBX for the users on the call
	and a FreePBX Manager. Any other provider goes to CRM's own method (spec 009)."""
	from crm.integrations.api import get_recording_url as crm_default

	if frappe.db.get_value("CRM Call Log", call_log_name, "telephony_medium") != "FreePBX":
		return crm_default(call_log_name)
	call = get_call_for_user(call_log_name, frappe.session.user, "CRM Call Log")
	return stream_recording(get_saved_path(call.recording_url))
