"""Clean-up for the Playwright tests (tests/e2e). Staff can't delete call logs (spec 009
decision 11), so the tests delete their own fake calls through `bench execute`, which runs as
Administrator. Not whitelisted: it can't be reached over HTTP."""

import frappe


def delete_calls(names: list[str]):
	for name in names:
		for doctype in ("Call Log", "CRM Call Log"):
			if frappe.db.table_exists(doctype) and frappe.db.exists(doctype, name):
				frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)


def delete_classification(key: str):
	"""A number a test classified: its record and that record's Contacts, ToDos, the
	classification and every call from the number."""
	classification = frappe.db.get_value(
		"FreePBX Call Classification", key, ["reference_doctype", "reference_name"], as_dict=True
	)
	if not classification:
		return
	calls = frappe.get_all(
		"Dynamic Link",
		filters={"link_doctype": "FreePBX Call Classification", "link_name": key, "parenttype": "Call Log"},
		pluck="parent",
	)
	delete_calls(calls)
	for todo in frappe.get_all(
		"ToDo", filters={"reference_type": "FreePBX Call Classification", "reference_name": key}, pluck="name"
	):
		frappe.delete_doc("ToDo", todo, ignore_permissions=True, force=True)
	frappe.delete_doc("FreePBX Call Classification", key, ignore_permissions=True, force=True)
	if classification.reference_name:
		contacts = frappe.get_all(
			"Dynamic Link",
			filters={
				"link_doctype": classification.reference_doctype,
				"link_name": classification.reference_name,
				"parenttype": "Contact",
			},
			pluck="parent",
		)
		frappe.delete_doc(
			classification.reference_doctype,
			classification.reference_name,
			ignore_permissions=True,
			force=True,
		)
		for contact in contacts:
			frappe.delete_doc("Contact", contact, ignore_permissions=True, force=True)
