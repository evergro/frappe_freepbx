"""Turn an unknown number into a Lead, Customer or Supplier and link its calls (spec 010
decisions 5 to 7). Records are made with the user's own permissions, so nobody can make a
Customer here that they could not make in Desk."""

import frappe
from frappe import _

from freepbx.services.apps import is_erpnext_installed
from freepbx.services.call_log import get_call_doctype
from freepbx.services.classification import close_todos
from freepbx.services.numbers import get_match_key
from freepbx.services.parties import get_digits

PRIMARY_CONTACT = {"Customer": "customer_primary_contact", "Supplier": "supplier_primary_contact"}
TITLE_FIELD = {"Customer": "customer_name", "Supplier": "supplier_name"}


def get_choices() -> list[str]:
	"""Customer and Supplier exist only with ERPNext (decision 5)."""
	return ["Lead", "Customer", "Supplier"] if is_erpnext_installed() else ["Lead"]


def classify(classification, classify_as: str, name: str = "", existing: str = "") -> dict:
	if classification.status != "Open":
		frappe.throw(_("This number is already {0}.").format(_(classification.status).lower()))
	if classify_as not in get_choices():
		frappe.throw(_("A number can be classified as {0}.").format(", ".join(get_choices())))
	if not existing and not (name or "").strip():
		frappe.throw(_("Give the {0} a name.").format(_(classify_as)))

	links = make_record(classify_as, classification, (name or "").strip(), existing)
	classification.update(
		{
			"status": "Classified",
			"classified_as": classify_as,
			"reference_doctype": links[0][0],
			"reference_name": links[0][1],
		}
	)
	classification.save(ignore_permissions=True)
	relinked = relink_calls(classification.name, links)
	close_todos(classification.name)
	doctype, record = links[0]
	title_field = frappe.get_meta(doctype).title_field or "name"
	title = frappe.db.get_value(doctype, record, title_field) or record
	return {"doctype": doctype, "name": record, "title": title, "calls": relinked}


def make_record(classify_as: str, classification, name: str, existing: str) -> list[tuple[str, str]]:
	"""(doctype, name) of the record, then of its Contact when there is one."""
	number = classification.display_number
	if classify_as == "Lead":
		return [make_lead(name, number, classification.user)]
	if existing:
		if not frappe.has_permission(classify_as, "write", existing):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		return [(classify_as, existing), ("Contact", add_number_to_contact(classify_as, existing, number))]
	record = make_party(classify_as, name, number)
	return [(classify_as, record.name), ("Contact", record.get(PRIMARY_CONTACT[classify_as]))]


def make_lead(name: str, number: str, owner: str) -> tuple[str, str]:
	doctype = "Lead" if is_erpnext_installed() else "CRM Lead"
	lead = frappe.get_doc({"doctype": doctype, "first_name": name, "mobile_no": number, "lead_owner": owner})
	lead.insert()
	return doctype, lead.name


def make_party(doctype: str, name: str, number: str):
	"""ERPNext makes the primary Contact with the number itself when `mobile_no` is given."""
	values = {"doctype": doctype, TITLE_FIELD[doctype]: name, "mobile_no": number}
	if doctype == "Customer":
		values["customer_group"] = get_customer_group()
	return frappe.get_doc(values).insert()


def get_customer_group() -> str:
	"""The standard default in Selling Settings, passed explicitly so a stale cached default
	can't pick another one."""
	group = frappe.db.get_single_value("Selling Settings", "customer_group")
	if not group or frappe.db.get_value("Customer Group", group, "is_group"):
		frappe.throw(
			_(
				"Set a Default Customer Group that is not a group in Selling Settings, so a Customer can be made."
			)
		)
	return group


def add_number_to_contact(doctype: str, name: str, number: str) -> str:
	"""Adds the number to the record's primary Contact, or makes that Contact (decision 6)."""
	record = frappe.get_doc(doctype, name)
	contact_name = record.get(PRIMARY_CONTACT[doctype])
	if not contact_name:
		contact = frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": record.get(TITLE_FIELD[doctype]),
				"phone_nos": [{"phone": number, "is_primary_mobile_no": 1}],
				"links": [{"link_doctype": doctype, "link_name": name}],
			}
		).insert()
		record.set(PRIMARY_CONTACT[doctype], contact.name)
		record.save()
		return contact.name
	contact = frappe.get_doc("Contact", contact_name)
	key = get_match_key(number)
	if not any(get_match_key(phone.phone) == key for phone in contact.phone_nos):
		contact.append("phone_nos", {"phone": number, "is_primary_mobile_no": not contact.mobile_no})
		contact.save()
	return contact_name


def relink_calls(key: str, links: list[tuple[str, str]]) -> int:
	"""Every call with this number links to the record too. Only links are added (decision 7),
	and the mirror (spec 007) carries them to CRM Call Log."""
	doctype = get_call_doctype()
	names = find_calls(doctype, key)
	for name in names:
		call = frappe.get_doc(doctype, name)
		if doctype == "CRM Call Log":
			call.reference_doctype, call.reference_docname = links[0]
		else:
			for link_doctype, link_name in links:
				if not any(
					row.link_doctype == link_doctype and row.link_name == link_name for row in call.links
				):
					call.append("links", {"link_doctype": link_doctype, "link_name": link_name})
		call.save(ignore_permissions=True)
	return len(names)


def find_calls(doctype: str, key: str) -> list[str]:
	table = frappe.qb.DocType(doctype)
	return (
		frappe.qb.from_(table)
		.select(table.name)
		.where(get_digits(table["from"]).like(f"%{key}") | get_digits(table.to).like(f"%{key}"))
		.run(pluck=True)
	)


def find_records(doctype: str, text: str) -> list[dict]:
	"""Customers or Suppliers the user can see whose name contains the text, to pick one."""
	if doctype not in TITLE_FIELD:
		frappe.throw(_("Only a Customer or Supplier can be picked."))
	title = TITLE_FIELD[doctype]
	rows = frappe.get_list(
		doctype,
		or_filters={"name": ("like", f"%{text}%"), title: ("like", f"%{text}%")},
		fields=["name", f"{title} as title"],
		limit_page_length=6,
		order_by="modified desc",
	)
	return [{"name": row.name, "title": row.title or row.name} for row in rows]
