"""Test Suppliers and Leads with numbers and past calls, for trying the phone by hand.

Create: bench --site evergro.local execute freepbx.tests.demo_data.create --kwargs '{"user": "you@example.com"}'
Remove: bench --site evergro.local execute freepbx.tests.demo_data.delete

Every record ends in "(test)". Numbers marked SAFE are the PBX extension 302, so calling them
rings a desk phone. The other numbers are made up: do not press Call on them.
"""

import frappe
from frappe.utils import add_to_date, now_datetime

SUPPLIERS = (
	("Greenfield Supplies (test)", "Sipho", "Dlamini (test)", "302"),  # SAFE
	("Lawn Pro Equipment (test)", "Maria", "Botha (test)", "0715550187"),
	("Irrigation Direct (test)", "Thandi", "Nkosi (test)", "0115550142"),
)
LEADS = (
	("Naledi", "Mokoena (test)", "302"),  # SAFE
	("Pieter", "van Wyk (test)", "0825550199"),
	("Zanele", "Khumalo (test)", "0635550123"),
)
# (minutes ago, direction, status, talk seconds)
CALLS = (
	(15, "Incoming", "No Answer", 0),
	(240, "Outgoing", "Completed", 252),
	(2900, "Incoming", "Completed", 63),
)


def create(user: str = "Administrator", extension: str = "305"):
	for supplier, first_name, last_name, number in SUPPLIERS:
		make_supplier(supplier, first_name, last_name, number)
		add_calls("Supplier", supplier, number, user, extension)
	for first_name, last_name, number in LEADS:
		lead = make_lead(first_name, last_name, number)
		add_calls("Lead", lead, number, user, extension)
	frappe.db.commit()
	print("Created", len(SUPPLIERS), "suppliers and", len(LEADS), "leads ending in (test)")


def make_supplier(name: str, first_name: str, last_name: str, number: str):
	if not frappe.db.exists("Supplier", name):
		group = frappe.db.get_value("Supplier Group", {"is_group": 0})
		frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_group": group}).insert()
	if frappe.db.get_value("Supplier", name, "supplier_primary_contact"):
		return
	contact = frappe.get_doc({"doctype": "Contact", "first_name": first_name, "last_name": last_name})
	contact.append("phone_nos", {"phone": number, "is_primary_mobile_no": 1})
	contact.append("links", {"link_doctype": "Supplier", "link_name": name})
	contact.insert()
	supplier = frappe.get_doc("Supplier", name)
	supplier.supplier_primary_contact = contact.name
	supplier.save()


def make_lead(first_name: str, last_name: str, number: str) -> str:
	name = frappe.db.get_value("Lead", {"first_name": first_name, "last_name": last_name})
	if name:
		return name
	return (
		frappe.get_doc(
			{"doctype": "Lead", "first_name": first_name, "last_name": last_name, "mobile_no": number}
		)
		.insert()
		.name
	)


def add_calls(doctype: str, name: str, number: str, user: str, extension: str):
	if frappe.db.exists(
		"Dynamic Link", {"parenttype": "Call Log", "link_doctype": doctype, "link_name": name}
	):
		return
	for minutes_ago, direction, status, duration in CALLS:
		incoming = direction == "Incoming"
		call = frappe.get_doc(
			{
				"doctype": "Call Log",
				"id": "test-" + frappe.generate_hash(length=10),
				"type": direction,
				"status": status,
				"duration": duration,
				"from": number if incoming else extension,
				"to": extension if incoming else number,
				"medium": extension,
				"employee_user_id": user,
				"start_time": add_to_date(now_datetime(), minutes=-minutes_ago),
			}
		)
		call.append("links", {"link_doctype": doctype, "link_name": name})
		call.insert(ignore_permissions=True)


def delete():
	for name in frappe.get_all("Call Log", filters={"id": ("like", "test-%")}, pluck="name"):
		frappe.delete_doc("Call Log", name, force=True, ignore_permissions=True)
	for name in frappe.get_all("Lead", filters={"last_name": ("like", "%(test)")}, pluck="name"):
		frappe.delete_doc("Lead", name, force=True, ignore_permissions=True)
	for name in frappe.get_all("Contact", filters={"last_name": ("like", "%(test)")}, pluck="name"):
		frappe.delete_doc("Contact", name, force=True, ignore_permissions=True)
	for name in frappe.get_all("Supplier", filters={"supplier_name": ("like", "%(test)")}, pluck="name"):
		frappe.delete_doc("Supplier", name, force=True, ignore_permissions=True)
	frappe.db.commit()
	print("Deleted the (test) records")
