import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date, now_datetime

from freepbx.api import call_log as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user
from freepbx.services.apps import is_crm_installed, is_erpnext_installed

CALLER = "call-owner@freepbx.test"
STRANGER = "call-stranger@freepbx.test"
MANAGER = "call-manager@freepbx.test"


class TestCallLog(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_agent(CALLER, "9331")
		make_agent(STRANGER, "9332")
		frappe.get_doc("User", make_user(MANAGER)).add_roles("FreePBX Manager")

	def tearDown(self):
		frappe.set_user("Administrator")

	def start(self, number="+27 82 555 0142", direction="Outgoing"):
		frappe.set_user(CALLER)
		return api.start_call(number, direction)["name"]

	def test_outgoing_call_writes_call_log(self):
		if not is_erpnext_installed():
			self.skipTest("ERPNext is not installed")
		call = frappe.get_doc("Call Log", self.start())
		self.assertTrue(call.id.startswith("fpbx-"))
		self.assertEqual((call.status, call.type, call.medium), ("Queued", "Outgoing", "9331"))
		self.assertEqual(
			(call.get("from"), call.to, call.employee_user_id), ("9331", "+27 82 555 0142", CALLER)
		)

	def test_incoming_call_starts_ringing(self):
		call = frappe.get_doc("Call Log", self.start("0825550142", "Incoming"))
		self.assertEqual((call.status, call.get("from"), call.to), ("Ringing", "0825550142", "9331"))

	def test_user_not_on_call_cannot_update(self):
		name = self.start()
		frappe.set_user(STRANGER)
		with self.assertRaises(frappe.PermissionError):
			api.update_call(name, "In Progress")

	def test_manager_can_update(self):
		name = self.start()
		frappe.set_user(MANAGER)
		self.assertEqual(api.update_call(name, "Ringing")["status"], "Ringing")

	def test_user_without_agent_cannot_start(self):
		frappe.set_user(MANAGER)
		with self.assertRaises(frappe.PermissionError):
			api.start_call("302", "Outgoing")

	def test_status_never_moves_back(self):
		name = self.start()
		api.update_call(name, "In Progress")
		self.assertEqual(api.update_call(name, "Ringing")["status"], "In Progress")
		api.update_call(name, "Completed")
		self.assertEqual(api.update_call(name, "Failed")["status"], "Completed")

	def test_completed_call_has_talk_duration(self):
		name = self.start()
		api.update_call(name, "In Progress")
		frappe.db.set_value("Call Log", name, "start_time", add_to_date(now_datetime(), seconds=-42))
		api.update_call(name, "Completed")
		self.assertAlmostEqual(frappe.db.get_value("Call Log", name, "duration"), 42, delta=2)

	def test_rejects_unknown_status_and_direction(self):
		name = self.start()
		with self.assertRaises(frappe.ValidationError):
			api.update_call(name, "Initiated-ish")
		with self.assertRaises(frappe.ValidationError):
			api.start_call("302", "Sideways")

	def test_fork_path_writes_crm_call_log(self):
		if not is_crm_installed():
			self.skipTest("CRM is not installed")
		frappe.set_user(CALLER)
		name = api.create_call_log("302", "Outgoing")
		call = frappe.get_doc("CRM Call Log", name)
		self.assertEqual((call.status, call.caller, call.telephony_medium), ("Initiated", CALLER, "FreePBX"))
		self.assertEqual(api.update_call_log(name, "Ringing")["status"], "Ringing")
		frappe.set_user(STRANGER)
		with self.assertRaises(frappe.PermissionError):
			api.update_call_log(name, "Completed")
