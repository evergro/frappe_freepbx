"""Clean-up for the Playwright tests (tests/e2e). Staff can't delete call logs (spec 009
decision 11), so the tests delete their own fake calls through `bench execute`, which runs as
Administrator. Not whitelisted: it can't be reached over HTTP."""

import frappe


def delete_calls(names: list[str]):
	for name in names:
		for doctype in ("Call Log", "CRM Call Log"):
			if frappe.db.table_exists(doctype) and frappe.db.exists(doctype, name):
				frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)
