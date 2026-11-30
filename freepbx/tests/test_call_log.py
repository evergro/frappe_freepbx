import unittest

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date, now_datetime

from freepbx.api import call_log as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent import get_session_agent
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user
from freepbx.services import call_log
from freepbx.services.apps import is_crm_installed, is_erpnext_installed

CALLER = "call-owner@freepbx.test"
STRANGER = "call-stranger@freepbx.test"
MANAGER = "call-manager@freepbx.test"


def make_crm_call_log(number="302"):
	"""A CRM Call Log for the session user, the way CRM's own lead and deal pages get one."""
	call = call_log.start_call(get_session_agent(), number, "Outgoing", doctype="CRM Call Log")
	call.insert(ignore_permissions=True)
	return call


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
		call = frappe.get_doc(call_log.get_call_doctype(), self.start("0825550142", "Incoming"))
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
		doctype = call_log.get_call_doctype()
		frappe.db.set_value(doctype, name, "start_time", add_to_date(now_datetime(), seconds=-42))
		api.update_call(name, "Completed")
		self.assertAlmostEqual(frappe.db.get_value(doctype, name, "duration"), 42, delta=2)

	def test_rejects_unknown_status_and_direction(self):
		name = self.start()
		with self.assertRaises(frappe.ValidationError):
			api.update_call(name, "Initiated-ish")
		with self.assertRaises(frappe.ValidationError):
			api.start_call("302", "Sideways")

	def test_crm_only_call_points_at_the_crm_lead(self):
		if not is_crm_installed() or is_erpnext_installed():
			self.skipTest("Needs CRM without ERPNext")
		lead = frappe.get_doc(
			{"doctype": "CRM Lead", "first_name": "Thandi", "mobile_no": "0825550191"}
		).insert()
		frappe.set_user(CALLER)
		result = api.start_call("+27 82 555 0191", "Outgoing")
		self.assertEqual(result["party"], {"doctype": "CRM Lead", "name": lead.name, "title": "Thandi"})
		call = frappe.get_doc("CRM Call Log", result["name"])
		self.assertEqual((call.reference_doctype, call.reference_docname), ("CRM Lead", lead.name))

	def test_crm_only_call_to_unknown_number_has_no_party(self):
		if not is_crm_installed() or is_erpnext_installed():
			self.skipTest("Needs CRM without ERPNext")
		frappe.set_user(CALLER)
		result = api.start_call("0825550999", "Outgoing")
		self.assertEqual((result["contact"], result["party"]), (None, None))

	def test_the_old_fork_paths_are_gone(self):
		for method in ("get_sip_config", "create_call_log", "update_call_log"):
			with self.assertRaises(AttributeError):
				frappe.get_attr(f"freepbx.api.{method}")
		self.assertFalse(hasattr(api, "create_call_log") or hasattr(api, "update_call_log"))


class TestWrapUp(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise unittest.SkipTest("ERPNext is not installed")
		make_agent(CALLER, "9331")
		make_agent(STRANGER, "9332")
		from freepbx.install import add_call_types

		add_call_types()

	def tearDown(self):
		frappe.set_user("Administrator")

	def start(self):
		frappe.set_user(CALLER)
		return api.start_call("0825550142", "Outgoing")["name"]

	def test_saves_notes_and_outcome(self):
		name = self.start()
		api.save_wrap_up(name, "Wants a quote for the back lawn", "Quote requested")
		call = frappe.get_doc("Call Log", name)
		self.assertEqual(
			(call.summary, call.type_of_call), ("Wants a quote for the back lawn", "Quote requested")
		)

	def test_notes_saved_during_the_call_keep_the_outcome(self):
		name = self.start()
		api.save_wrap_up(name, "First note", "Schedule confirmed")
		api.save_wrap_up(name, "First note, then more")
		call = frappe.get_doc("Call Log", name)
		self.assertEqual((call.summary, call.type_of_call), ("First note, then more", "Schedule confirmed"))

	def test_user_not_on_call_cannot_save(self):
		name = self.start()
		frappe.set_user(STRANGER)
		with self.assertRaises(frappe.PermissionError):
			api.save_wrap_up(name, "Not my call", "No action")

	def test_unknown_outcome_is_refused(self):
		name = self.start()
		with self.assertRaises(frappe.LinkValidationError):
			api.save_wrap_up(name, "", "Not an outcome")

	def test_config_lists_the_outcomes(self):
		from freepbx.services.call_log import DEFAULT_CALL_TYPES, get_call_types

		self.assertTrue(set(DEFAULT_CALL_TYPES) <= set(get_call_types()))

	def test_crm_call_log_keeps_notes_in_an_fcrm_note(self):
		if not is_crm_installed():
			self.skipTest("CRM is not installed")
		frappe.set_user(CALLER)
		call = make_crm_call_log()
		call_log.save_wrap_up(call, "Call back on Monday")
		call_log.save_wrap_up(call, "Call back on Tuesday")
		self.assertEqual(
			frappe.db.get_value("FCRM Note", call.reload().note, "content"), "Call back on Tuesday"
		)
