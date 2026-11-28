import unittest

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.api import call_log as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent
from freepbx.services.apps import is_crm_installed, is_erpnext_installed

USER = "task-owner@freepbx.test"
STRANGER = "task-stranger@freepbx.test"
NUMBER = "082 555 9861"


class TestAddTask(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise unittest.SkipTest("ERPNext is not installed")
		frappe.db.set_single_value("FreePBX Settings", "match_digits", 9)
		cls.customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "Task Customer",
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
				"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			}
		).insert()
		contact = frappe.get_doc({"doctype": "Contact", "first_name": "Task Contact"})
		contact.append("phone_nos", {"phone": NUMBER, "is_primary_mobile_no": 1})
		contact.append("links", {"link_doctype": "Customer", "link_name": cls.customer.name})
		contact.insert()
		make_agent(USER, "9351")
		make_agent(STRANGER, "9352")

	def tearDown(self):
		frappe.set_user("Administrator")

	def start(self, number=NUMBER):
		frappe.set_user(USER)
		return api.start_call(number, "Outgoing")["name"]

	def test_todo_references_the_matched_customer_and_is_assigned_to_the_user(self):
		task = api.add_task(self.start(), "Send the quote", "2026-12-01")
		todo = frappe.get_doc("ToDo", task["name"])
		self.assertEqual((todo.reference_type, todo.reference_name), ("Customer", self.customer.name))
		self.assertEqual((todo.allocated_to, str(todo.date)), (USER, "2026-12-01"))
		self.assertEqual(task["reference_title"], "Task Customer")

	def test_unmatched_call_gets_the_call_log(self):
		name = self.start("0215550000")
		task = api.add_task(name, "Find out who this was")
		todo = frappe.get_doc("ToDo", task["name"])
		self.assertEqual(
			(todo.reference_type, todo.reference_name, task["reference_title"]), ("Call Log", name, None)
		)

	def test_title_is_escaped(self):
		task = api.add_task(self.start(), "<img src=x onerror=alert(1)>")
		self.assertNotIn("<img", frappe.db.get_value("ToDo", task["name"], "description"))

	def test_user_not_on_call_cannot_add(self):
		name = self.start()
		frappe.set_user(STRANGER)
		with self.assertRaises(frappe.PermissionError):
			api.add_task(name, "Not my call")

	def test_empty_title_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			api.add_task(self.start(), "  ")

	def test_crm_call_log_gets_a_crm_task(self):
		if not is_crm_installed():
			self.skipTest("CRM is not installed")
		from freepbx.services import tasks

		frappe.set_user(USER)
		with self.assertRaises(frappe.PermissionError):
			tasks.add_task(
				frappe.get_doc("CRM Call Log", api.create_call_log("303", "Outgoing")), USER, "No rights"
			)
		frappe.set_user("Administrator")
		frappe.get_doc("User", USER).add_roles("Sales User")
		frappe.set_user(USER)
		call = frappe.get_doc("CRM Call Log", api.create_call_log("302", "Outgoing"))
		task = tasks.add_task(call, USER, "Call back", "2026-12-02")
		crm_task = frappe.get_doc("CRM Task", task["name"])
		self.assertEqual((crm_task.assigned_to, crm_task.status), (USER, "Todo"))
