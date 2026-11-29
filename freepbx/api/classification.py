import frappe

from freepbx.services import classification


@frappe.whitelist(methods=["POST"])
def disregard_number(classification_name: str) -> dict:
	"""Never ask about this number again. Only the user asked, or a FreePBX Manager (spec 010)."""
	doc = classification.get_classification_for_user(classification_name, frappe.session.user)
	return classification.disregard(doc)
