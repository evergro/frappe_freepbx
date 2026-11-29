import frappe

from freepbx.services import classification, classify_records


@frappe.whitelist(methods=["POST"])
def disregard_number(classification_name: str) -> dict:
	"""Never ask about this number again. Only the user asked, or a FreePBX Manager (spec 010)."""
	doc = classification.get_classification_for_user(classification_name, frappe.session.user)
	return classification.disregard(doc)


@frappe.whitelist(methods=["POST"])
def classify_number(classification_name: str, classify_as: str, name: str = "", existing: str = "") -> dict:
	"""Make a Lead, Customer or Supplier for the number, or add it to an existing Customer or
	Supplier, and link every call from it. Only the user asked, or a FreePBX Manager."""
	doc = classification.get_classification_for_user(classification_name, frappe.session.user)
	return classify_records.classify(doc, classify_as, name, existing)


@frappe.whitelist(methods=["GET"])
def find_records(doctype: str, text: str = "") -> list[dict]:
	"""Customers or Suppliers to pick from, by name, with the user's own permissions."""
	return classify_records.find_records(doctype, text)
