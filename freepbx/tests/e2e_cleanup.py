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


PARTY_NAMES = {"Customer": "Evergro Test Customer (test)", "Supplier": "Evergro Test Supplier (test)"}


def remove_call_links(link_doctype: str, link_name: str):
	"""Drop the links from Call Logs to a deleted test record, and keep the calls. A Call Log keeps a
	link to a deleted record's name, so the next test record with that name would list its calls."""
	frappe.db.delete(
		"Dynamic Link",
		{"parenttype": "Call Log", "link_doctype": link_doctype, "link_name": link_name},
	)


def make_party(doctype: str, number: str) -> str:
	"""A Customer or Supplier ending in "(test)" with the given primary mobile. The number comes from
	the test environment, so no real number is written into the repo. Replaces an old one."""
	name = PARTY_NAMES[doctype]
	delete_party(doctype, name)
	if doctype == "Customer":
		group = frappe.db.get_value("Customer Group", {"is_group": 0})
		party = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": name,
				"customer_type": "Individual",
				"customer_group": group,
			}
		)
	else:
		group = frappe.db.get_value("Supplier Group", {"is_group": 0})
		party = frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_group": group})
	party.insert(ignore_permissions=True)
	remove_call_links(doctype, party.name)
	contact = frappe.get_doc({"doctype": "Contact", "first_name": "Test", "last_name": "(test)"})
	contact.append("phone_nos", {"phone": number, "is_primary_mobile_no": 1})
	contact.append("links", {"link_doctype": doctype, "link_name": party.name})
	contact.insert(ignore_permissions=True)
	remove_call_links("Contact", contact.name)
	frappe.db.set_value(doctype, party.name, f"{doctype.lower()}_primary_contact", contact.name)
	frappe.db.set_value(doctype, party.name, "mobile_no", number)
	frappe.db.commit()
	return party.name


def delete_party(doctype: str, name: str):
	"""A test party and its Contacts. Never its calls: a call linked to the party may be a real one,
	so a test deletes only the Call Logs it made itself, by name, with `delete_calls`."""
	if not frappe.db.exists(doctype, name):
		return
	links = {"link_doctype": doctype, "link_name": name}
	frappe.db.set_value(doctype, name, f"{doctype.lower()}_primary_contact", None)
	contacts = frappe.get_all("Dynamic Link", filters={**links, "parenttype": "Contact"}, pluck="parent")
	for contact in contacts:
		remove_call_links("Contact", contact)
		frappe.delete_doc("Contact", contact, ignore_permissions=True, force=True)
	remove_call_links(doctype, name)
	frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)
	frappe.db.commit()


def add_transfer_target(label: str, number: str):
	"""A ring group row in FreePBX Settings, so a test can transfer to an extension."""
	remove_transfer_target(label)
	settings = frappe.get_single("FreePBX Settings")
	settings.append("transfer_targets", {"label": label, "number": number})
	settings.save(ignore_permissions=True)
	frappe.db.commit()


def remove_transfer_target(label: str):
	settings = frappe.get_single("FreePBX Settings")
	settings.transfer_targets = [row for row in settings.transfer_targets if row.label != label]
	settings.save(ignore_permissions=True)
	frappe.db.commit()
