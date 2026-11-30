import frappe
from frappe import _
from frappe.model.document import Document

from freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent import is_manager


class FreePBXCallClassification(Document):
	"""One per unknown number, so a number is asked about once (spec 010)."""

	def validate(self):
		if not self.number.isdigit():
			frappe.throw(_("The match key must be digits only."))


def get_permission_query_conditions(user: str | None = None) -> str:
	user = user or frappe.session.user
	if is_manager(user):
		return ""
	return f"`tabFreePBX Call Classification`.`user` = {frappe.db.escape(user)}"


def has_permission(doc, ptype: str = "read", user: str | None = None) -> bool:
	user = user or frappe.session.user
	return is_manager(user) or doc.user == user
