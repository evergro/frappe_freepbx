import random

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.api import call_log as call_api
from freepbx.api import classification as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user
from freepbx.services.call_log import get_call_doctype
from freepbx.services.classification import CLASSIFICATION

CALLER = "classify-owner@freepbx.test"
STRANGER = "classify-stranger@freepbx.test"


def new_number() -> str:
	"""A made-up South African mobile number that no test record has."""
	return "08" + "".join(random.choices("0123456789", k=8))


class TestClassification(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_agent(CALLER, "9391")
		make_user(STRANGER)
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
