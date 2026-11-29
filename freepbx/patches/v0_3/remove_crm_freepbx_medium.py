import frappe

DOCTYPE = "CRM Telephony Agent"
FIELD = "default_medium"
MEDIUM = "FreePBX"


def execute():
	"""Our softphone answers CRM's Call buttons itself (spec 008), so CRM's calling medium needs
	no FreePBX option. Safe to run twice."""
	if not frappe.db.exists("DocType", DOCTYPE):
		return

	remove_option()
	frappe.clear_cache(doctype=DOCTYPE)
	if MEDIUM not in get_options():
		# Only where the option is really gone: our CRM fork still lists it in its own doctype.
		frappe.db.set_value(DOCTYPE, {FIELD: MEDIUM}, FIELD, None, update_modified=False)


def remove_option():
	name = frappe.db.get_value(
		"Property Setter", {"doc_type": DOCTYPE, "field_name": FIELD, "property": "options"}
	)
	if not name:
		return
	setter = frappe.get_doc("Property Setter", name)
	standard = (
		frappe.db.get_value("DocField", {"parent": DOCTYPE, "fieldname": FIELD}, "options") or ""
	).split("\n")
	# Take away only what we added: a CRM that lists FreePBX itself keeps it.
	options = [
		option for option in (setter.value or "").split("\n") if option != MEDIUM or MEDIUM in standard
	]
	if options == standard:
		setter.delete()
	else:
		setter.db_set("value", "\n".join(options))


def get_options() -> list[str]:
	field = frappe.get_meta(DOCTYPE).get_field(FIELD)
	return (field.options or "").split("\n") if field else []
