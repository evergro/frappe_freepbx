import random
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.api import call_log as call_api
from freepbx.api import classification as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user
from freepbx.services.call_log import get_call_doctype
from freepbx.services.classification import CLASSIFICATION

CALLER = "classify-owner@freepbx.test"
STRANGER = "classify-stranger@freepbx.test"
NO_RIGHTS = "classify-no-rights@freepbx.test"


def ensure_agent(user: str, extension: str):
	if not frappe.db.exists("FreePBX Telephony Agent", user):
		make_agent(user, extension)


def setup_users():
	ensure_agent(CALLER, "9391")
	frappe.get_doc("User", CALLER).add_roles("Sales User", "Purchase Master Manager")
	ensure_agent(NO_RIGHTS, "9392")
	make_user(STRANGER)


def new_number() -> str:
	"""A made-up South African mobile number that no test record has."""
	return "08" + "".join(random.choices("0123456789", k=8))


class TestClassification(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		setup_users()
		cls.doctype = get_call_doctype()

	def tearDown(self):
		frappe.set_user("Administrator")

	def call(self, number: str, status: str = "Completed", direction: str = "Incoming") -> tuple[str, dict]:
		frappe.set_user(CALLER)
		name = call_api.start_call(number, direction)["name"]
		result = call_api.update_call(name, status)
		frappe.set_user("Administrator")
		return name, result

	def count_todos(self, key: str) -> int:
		return frappe.db.count("ToDo", {"reference_type": CLASSIFICATION, "reference_name": key})

	def get_links(self, call_name: str) -> list:
		return [(link.link_doctype, link.link_name) for link in frappe.get_doc(self.doctype, call_name).links]

	def test_two_calls_from_one_unknown_number_ask_once(self):
		number = new_number()
		first, result = self.call(number)
		second, again = self.call("+27 " + number[1:])
		key = number[-9:]
		self.assertEqual((result["classification"], again["classification"]), (key, key))
		classification = frappe.get_doc(CLASSIFICATION, key)
		self.assertEqual((classification.user, classification.status), (CALLER, "Open"))
		self.assertEqual(self.count_todos(key), 1)
		self.assertEqual(frappe.db.get_value("ToDo", {"reference_name": key}, "allocated_to"), CALLER)
		for name in (first, second):
			self.assertIn((CLASSIFICATION, key), self.get_links(name))

	def test_a_missed_call_is_asked_about_too(self):
		number = new_number()
		self.call(number, "No Answer")
		self.assertTrue(frappe.db.exists(CLASSIFICATION, number[-9:]))

	def test_disregarded_number_never_asks_again(self):
		number = new_number()
		key = self.call(number)[1]["classification"]
		frappe.set_user(CALLER)
		self.assertEqual(api.disregard_number(key)["status"], "Disregarded")
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value("ToDo", {"reference_name": key}, "status"), "Closed")

		later, result = self.call(number)
		self.assertIsNone(result["classification"])
		self.assertEqual(self.count_todos(key), 1)
		self.assertNotIn((CLASSIFICATION, key), self.get_links(later))

	def test_known_number_is_not_asked_about(self):
		number = new_number()
		frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": "Known (test)",
				"phone_nos": [{"phone": number, "is_primary_mobile_no": 1}],
			}
		).insert(ignore_permissions=True)
		self.assertIsNone(self.call(number)[1]["classification"])
		self.assertFalse(frappe.db.exists(CLASSIFICATION, number[-9:]))

	def test_withheld_or_short_number_is_not_asked_about(self):
		self.assertIsNone(self.call("302", direction="Outgoing")[1]["classification"])
		self.assertIsNone(self.call("Anonymous")[1]["classification"])

	def test_only_the_user_asked_can_disregard(self):
		key = self.call(new_number())[1]["classification"]
		frappe.set_user(STRANGER)
		with self.assertRaises(frappe.PermissionError):
			api.disregard_number(key)
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value(CLASSIFICATION, key, "status"), "Open")

	def test_user_sees_only_their_own_classifications(self):
		key = self.call(new_number())[1]["classification"]
		frappe.set_user(STRANGER)
		self.assertNotIn(key, frappe.get_list(CLASSIFICATION, pluck="name"))
		frappe.set_user(CALLER)
		self.assertIn(key, frappe.get_list(CLASSIFICATION, pluck="name"))


class TestClassifyAsRecord(FrappeTestCase):
	"""Phase 2: make a Lead, Customer or Supplier and link every call from the number.

	ERPNext's `link_existing_conversations` (after a Contact insert) commits when it finds calls
	with the new number, which every test here has, so commits are blocked to keep the rollback."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		setup_users()
		cls.doctype = get_call_doctype()

	def setUp(self):
		self.enterContext(patch.object(frappe.db, "commit"))

	def tearDown(self):
		frappe.set_user("Administrator")

	def two_calls(self, user: str = CALLER) -> tuple[str, list[str]]:
		number = new_number()
		names = []
		for dialled in (number, "+27 " + number[1:]):
			frappe.set_user(user)
			name = call_api.start_call(dialled, "Incoming")["name"]
			result = call_api.update_call(name, "Completed")
			names.append(name)
		frappe.set_user("Administrator")
		return result["classification"], names

	def classify(self, key: str, classify_as: str, user: str = CALLER, **values) -> dict:
		frappe.set_user(user)
		try:
			return api.classify_number(key, classify_as, **values)
		finally:
			frappe.set_user("Administrator")

	def links_of(self, name: str) -> set:
		return {(link.link_doctype, link.link_name) for link in frappe.get_doc(self.doctype, name).links}

	def test_update_call_offers_the_choices(self):
		number = new_number()
		frappe.set_user(CALLER)
		name = call_api.start_call(number, "Incoming")["name"]
		self.assertEqual(
			call_api.update_call(name, "Completed")["classify_as"], ["Lead", "Customer", "Supplier"]
		)

	def test_supplier_makes_supplier_and_contact_and_relinks_both_calls(self):
		key, calls = self.two_calls()
		result = self.classify(key, "Supplier", name="Turf Direct (test)")
		supplier = frappe.get_doc("Supplier", result["name"])
		contact = supplier.supplier_primary_contact
		self.assertTrue(contact)
		self.assertTrue(
			frappe.get_all("Contact Phone", filters={"parent": contact, "phone": ("like", f"%{key[-7:]}")})
		)
		for name in calls:
			self.assertTrue({("Supplier", supplier.name), ("Contact", contact)} <= self.links_of(name))
		classification = frappe.get_doc(CLASSIFICATION, key)
		self.assertEqual(
			(classification.status, classification.classified_as, classification.reference_name),
			("Classified", "Supplier", supplier.name),
		)
		self.assertEqual(frappe.db.get_value("ToDo", {"reference_name": key}, "status"), "Closed")

	def test_lead_is_owned_by_the_user_and_both_calls_link_to_it(self):
		key, calls = self.two_calls()
		lead = frappe.get_doc("Lead", self.classify(key, "Lead", name="Thandi Mokoena (test)")["name"])
		self.assertEqual((lead.lead_owner, lead.mobile_no[-9:]), (CALLER, key))
		for name in calls:
			self.assertIn(("Lead", lead.name), self.links_of(name))

	def test_existing_customer_gets_the_number_on_its_contact(self):
		customer = frappe.get_doc(
			{"doctype": "Customer", "customer_name": "Hillside Estate (test)", "customer_group": "Individual"}
		).insert(ignore_permissions=True)
		key, calls = self.two_calls()
		result = self.classify(key, "Customer", existing=customer.name)
		contact = frappe.db.get_value("Customer", customer.name, "customer_primary_contact")
		self.assertEqual(result["name"], customer.name)
		self.assertTrue(
			frappe.get_all("Contact Phone", filters={"parent": contact, "phone": ("like", f"%{key[-7:]}")})
		)
		self.assertIn(("Customer", customer.name), self.links_of(calls[0]))

	def test_new_customer_needs_a_customer_group_that_is_not_a_group(self):
		key, _ = self.two_calls()
		frappe.db.set_single_value("Selling Settings", "customer_group", "All Customer Groups")
		with self.assertRaises(frappe.ValidationError):
			self.classify(key, "Customer", name="New Garden (test)")
		frappe.db.set_single_value("Selling Settings", "customer_group", "Individual")
		self.assertTrue(self.classify(key, "Customer", name="New Garden (test)")["name"])

	def test_a_classified_number_is_not_asked_about_again(self):
		key, _ = self.two_calls()
		self.classify(key, "Lead", name="Sipho Ndlovu (test)")
		frappe.set_user(CALLER)
		name = call_api.start_call("0" + key, "Incoming")["name"]
		self.assertIsNone(call_api.update_call(name, "Completed")["classification"])

	def test_only_the_user_asked_can_classify(self):
		key, _ = self.two_calls()
		with self.assertRaises(frappe.PermissionError):
			self.classify(key, "Lead", user=STRANGER, name="Someone (test)")

	def test_user_without_rights_to_make_a_supplier_cannot(self):
		key, _ = self.two_calls(NO_RIGHTS)
		with self.assertRaises(frappe.PermissionError):
			self.classify(key, "Supplier", user=NO_RIGHTS, name="Not Allowed (test)")
		self.assertEqual(frappe.db.get_value(CLASSIFICATION, key, "status"), "Open")

	def test_name_is_required_for_a_new_record(self):
		key, _ = self.two_calls()
		with self.assertRaises(frappe.ValidationError):
			self.classify(key, "Lead", name="  ")
