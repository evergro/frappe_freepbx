import frappe
from frappe import _

from freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent import get_session_agent
from freepbx.services import availability, transfer
from freepbx.services.call_log import get_call_types


@frappe.whitelist(methods=["POST"])
def get_sip_config():
	"""Connection details for the calling user's own extension only."""
	settings = frappe.get_single("FreePBX Settings")
	agent = get_session_agent()
	if not settings.enabled or not agent:
		return {"configured": False}

	password = agent.get_password("extension_password", raise_exception=False)
	if not password:
		return {"configured": False}

	return {
		"configured": True,
		"domain": settings.pbx_domain,
		"wss_url": settings.wss_url or f"wss://{settings.pbx_domain}:8089/ws",
		"stun": (settings.stun_server or "").strip(),
		"extension": agent.extension,
		"password": password,
		"display_name": agent.user_name or agent.extension,
		"availability": agent.availability or "Available",
		"reset_availability": availability.take_daily_reset(agent),
		**availability.get_dnd_codes(),
		"country_code": settings.country_code or "",
		"national_prefix": settings.national_prefix or "",
		"international_prefix": settings.international_prefix or "",
		"call_types": get_call_types(),
	}


@frappe.whitelist(methods=["GET"])
def get_transfer_targets() -> dict:
	"""Ring groups and colleagues a call can be transferred to. Never includes a password."""
	if not get_session_agent():
		frappe.throw(_("No FreePBX extension is set for your user."), frappe.PermissionError)
	return transfer.get_transfer_targets(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def set_availability(status: str) -> dict:
	"""Available or Away on the session user's own agent, after the PBX accepted the DND code."""
	agent = get_session_agent()
	if not agent:
		frappe.throw(_("No FreePBX extension is set for your user."), frappe.PermissionError)
	return availability.set_availability(agent, status)
