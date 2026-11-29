import frappe
from frappe import _
from frappe.utils import getdate, today

AGENT = "FreePBX Telephony Agent"
STATUSES = ("Available", "Away")
DEFAULT_CODES = {"dnd_on_code": "*78", "dnd_off_code": "*79", "dnd_toggle_code": "*76"}


def get_dnd_codes() -> dict:
	"""The FreePBX feature codes the phone dials to turn Do Not Disturb on and off, and the toggle
	code, whose hint it watches."""
	settings = frappe.get_cached_doc("FreePBX Settings")
	return {field: settings.get(field) or default for field, default in DEFAULT_CODES.items()}


def set_availability(agent, status: str) -> dict:
	"""Store what the PBX accepted. The phone calls this only after the DND code call worked,
	so Frappe never says Available while the PBX has DND on (spec 006 decision 2)."""
	if status not in STATUSES:
		frappe.throw(_("Availability must be Available or Away."))
	frappe.db.set_value(AGENT, agent.name, "availability", status)
	return {"availability": status}


def take_daily_reset(agent) -> bool:
	"""True once a day, and once after each login: the phone then dials the DND off code, so
	nobody stays Away all week by mistake (decision 1b)."""
	reset_on = agent.availability_reset_on
	if reset_on and getdate(reset_on) == getdate(today()):
		return False
	frappe.db.set_value(AGENT, agent.name, "availability_reset_on", today())
	return True


def on_login(login_manager):
	"""A new login makes the user Available on their next connection."""
	name = frappe.db.exists(AGENT, {"user": login_manager.user})
	if name:
		frappe.db.set_value(AGENT, name, "availability_reset_on", None)
