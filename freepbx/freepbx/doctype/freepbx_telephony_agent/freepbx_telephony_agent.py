import frappe
from frappe import _
from frappe.model.document import Document

AGENT_ROLE = "FreePBX Agent"
MANAGER_ROLES = {"System Manager", "FreePBX Manager"}


class FreePBXTelephonyAgent(Document):
	def validate(self):
		self.extension = (self.extension or "").strip()
		self.validate_extension()

	def validate_extension(self):
		if not self.extension.isdigit() or not 2 <= len(self.extension) <= 8:
			frappe.throw(_("The extension must be 2 to 8 digits, for example 305."))

		taken_by = frappe.db.get_value(
			"FreePBX Telephony Agent",
			{"extension": self.extension, "name": ("!=", self.name)},
			"user",
		)
		if taken_by:
			frappe.throw(_("Extension {0} is already assigned to {1}.").format(self.extension, taken_by))

	def on_update(self):
		if self.enabled:
			self.add_agent_role()

	def add_agent_role(self):
		if AGENT_ROLE in frappe.get_roles(self.user):
			return
		user = frappe.get_doc("User", self.user)
		user.flags.ignore_permissions = True
		# Old users can hold roles from uninstalled apps, which would fail link validation.
		user.flags.ignore_links = True
		user.add_roles(AGENT_ROLE)


def is_manager(user: str) -> bool:
	return bool(MANAGER_ROLES & set(frappe.get_roles(user)))


def get_permission_query_conditions(user: str | None = None) -> str:
	user = user or frappe.session.user
	if is_manager(user):
		return ""
	return f"`tabFreePBX Telephony Agent`.`user` = {frappe.db.escape(user)}"


def has_permission(doc, ptype: str = "read", user: str | None = None) -> bool:
	user = user or frappe.session.user
	return is_manager(user) or doc.user == user


def get_session_agent():
	"""The session user's own enabled agent, or None."""
	name = frappe.db.exists("FreePBX Telephony Agent", {"user": frappe.session.user, "enabled": 1})
	return frappe.get_doc("FreePBX Telephony Agent", name) if name else None
