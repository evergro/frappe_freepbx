import frappe

from freepbx.services.call_log import get_call_doctype

AGENT = "FreePBX Telephony Agent"


def get_transfer_targets(user: str) -> dict:
	"""Who a call can go to: the ring groups in FreePBX Settings and every other enabled agent,
	with Away and On a call worked out in Frappe, not read from the PBX (spec 005 decision 4)."""
	settings = frappe.get_single("FreePBX Settings")
	ring_groups = [{"label": row.label, "number": row.number} for row in settings.transfer_targets]
	agents = frappe.get_all(
		AGENT,
		filters={"enabled": 1, "user": ("!=", user)},
		fields=["user", "user_name", "extension", "availability"],
		order_by="user_name asc",
	)
	on_a_call = get_users_on_a_call([agent.user for agent in agents])
	colleagues = [
		{
			"name": agent.user_name or agent.user,
			"extension": agent.extension,
			"status": "On a call" if agent.user in on_a_call else (agent.availability or "Available"),
		}
		for agent in agents
	]
	return {"ring_groups": ring_groups, "colleagues": colleagues}


def get_users_on_a_call(users: list[str]) -> set:
	if not users:
		return set()
	if get_call_doctype() == "Call Log":
		filters = {"status": "In Progress", "employee_user_id": ("in", users)}
		return set(frappe.get_all("Call Log", filters=filters, pluck="employee_user_id"))
	rows = frappe.get_all(
		"CRM Call Log",
		filters={"status": "In Progress", "telephony_medium": "FreePBX"},
		fields=["caller", "receiver"],
	)
	return {user for row in rows for user in (row.caller, row.receiver) if user in users}
