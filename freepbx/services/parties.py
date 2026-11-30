import frappe
from frappe.query_builder.functions import IfNull
from pypika import CustomFunction
from pypika.terms import Criterion

from freepbx.services.apps import is_crm_installed, is_erpnext_installed
from freepbx.services.numbers import get_match_digits, get_match_key

# (doctype, title field, phone fields). Only doctypes that exist on the site are searched.
PHONE_FIELDS = (
	("Customer", "customer_name", ("mobile_no",)),
	("Supplier", "supplier_name", ("mobile_no",)),
	("Lead", "lead_name", ("mobile_no", "phone", "whatsapp_no")),
)
CRM_PHONE_FIELDS = (
	("CRM Lead", "lead_name", ("mobile_no", "phone")),
	("CRM Deal", "lead_name", ("mobile_no", "phone")),
)
PARTY_ORDER = ("Customer", "Supplier", "Lead", "CRM Lead", "CRM Deal", "Contact")
RegexpReplace = CustomFunction("REGEXP_REPLACE", ["value", "pattern", "replacement"])


def find_parties(number: str) -> list[dict]:
	"""Contacts, Leads (ERPNext and CRM), CRM Deals, Customers and Suppliers whose number ends with the same digits."""
	digits = get_match_digits()
	key = get_match_key(number, digits)
	if len(key) < digits:
		return []

	parties = find_contacts(key)
	if is_erpnext_installed():
		parties += find_linked_parties([party["name"] for party in parties])
		for doctype, title_field, fields in PHONE_FIELDS:
			parties += find_by_fields(doctype, title_field, fields, key)
	if is_crm_installed():
		for doctype, title_field, fields in CRM_PHONE_FIELDS:
			parties += find_by_fields(doctype, title_field, fields, key)
	return sort_unique(parties)


def get_digits(column):
	"""The column with everything but digits removed, so 082-555 0142 compares as 0825550142."""
	return RegexpReplace(IfNull(column, ""), "[^0-9]", "")


def find_contacts(key: str) -> list[dict]:
	contact = frappe.qb.DocType("Contact")
	phone = frappe.qb.DocType("Contact Phone")
	pattern = f"%{key}"
	rows = (
		frappe.qb.from_(contact)
		.left_join(phone)
		.on((phone.parent == contact.name) & (phone.parenttype == "Contact"))
		.select(contact.name, contact.full_name.as_("title"))
		.distinct()
		.where(
			get_digits(phone.phone).like(pattern)
			| get_digits(contact.mobile_no).like(pattern)
			| get_digits(contact.phone).like(pattern)
		)
		.run(as_dict=True)
	)
	return [{"doctype": "Contact", "name": row.name, "title": row.title or row.name} for row in rows]


def find_linked_parties(contacts: list[str]) -> list[dict]:
	if not contacts:
		return []
	links = frappe.get_all(
		"Dynamic Link",
		filters={
			"parenttype": "Contact",
			"parent": ("in", contacts),
			"link_doctype": ("in", ("Customer", "Supplier")),
		},
		fields=["link_doctype", "link_name", "link_title"],
	)
	return [
		{"doctype": link.link_doctype, "name": link.link_name, "title": link.link_title or link.link_name}
		for link in links
	]


def find_by_fields(doctype: str, title_field: str, fields: tuple, key: str) -> list[dict]:
	table = frappe.qb.DocType(doctype)
	condition = Criterion.any(get_digits(table[field]).like(f"%{key}") for field in fields)
	rows = (
		frappe.qb.from_(table)
		.select(table.name, table[title_field].as_("title"))
		.where(condition)
		.run(as_dict=True)
	)
	return [{"doctype": doctype, "name": row.name, "title": row.title or row.name} for row in rows]


def sort_unique(parties: list[dict]) -> list[dict]:
	unique = {(party["doctype"], party["name"]): party for party in parties}
	return sorted(unique.values(), key=lambda party: PARTY_ORDER.index(party["doctype"]))
