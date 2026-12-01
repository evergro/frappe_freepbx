"""The webhook OpenAI calls for Realtime SIP calls (spec 013)."""

import json

import frappe
from frappe import _

from freepbx.services.ai_receptionist import SETTINGS, handle_event, is_signature_valid


@frappe.whitelist(allow_guest=True, methods=["POST"])
def receive_event():
	"""Guest by design: OpenAI cannot log in. The signature is the login, checked before the body is read."""
	headers = frappe.request.headers
	body = frappe.request.get_data()
	secret = frappe.get_single(SETTINGS).get_password("webhook_secret", raise_exception=False)
	webhook_id = headers.get("webhook-id")
	if not is_signature_valid(
		secret, webhook_id, headers.get("webhook-timestamp"), headers.get("webhook-signature"), body
	):
		raise frappe.AuthenticationError(_("Invalid webhook signature"))
	try:
		event = json.loads(body)
	except ValueError:
		frappe.throw(_("The webhook body is not JSON"))
	return handle_event(webhook_id, event)
