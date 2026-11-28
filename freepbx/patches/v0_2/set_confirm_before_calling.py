import frappe


def execute():
	"""A new field on a Single gets no stored default, so set it once. Safe to run twice."""
	singles = frappe.qb.DocType("Singles")
	stored = (
		frappe.qb.from_(singles)
		.select(singles.value)
		.where((singles.doctype == "FreePBX Settings") & (singles.field == "confirm_before_calling"))
		.run()
	)
	if not stored:
		frappe.db.set_single_value("FreePBX Settings", "confirm_before_calling", 1)
