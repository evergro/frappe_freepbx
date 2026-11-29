import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime

from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent
from freepbx.services import call_log
from freepbx.services.apps import is_crm_installed
from freepbx.services.call_history import app_write

OWNER = "history-owner@freepbx.test"


class TestCallHistory(FrappeTestCase):
	"""A call log can't be deleted, and the facts of a call can't be edited by hand."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.agent = make_agent(OWNER, "9381")

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_call(self):
		call = call_log.start_call(self.agent, "0825550181", "Outgoing")
		call.insert(ignore_permissions=True)
		return frappe.get_doc(call.doctype, call.name)

	def test_staff_cannot_delete_a_call_log(self):
		call = self.make_call()
		frappe.set_user(OWNER)
		with self.assertRaises(frappe.PermissionError):
			frappe.delete_doc(call.doctype, call.name, ignore_permissions=True)
		frappe.set_user("Administrator")
		self.assertTrue(frappe.db.exists(call.doctype, call.name))

	def test_crm_copy_cannot_be_deleted_either(self):
		if not is_crm_installed():
			self.skipTest("CRM is not installed")
		call = self.make_call()
		frappe.set_user(OWNER)
		with self.assertRaises(frappe.PermissionError):
			frappe.delete_doc("CRM Call Log", call.name, ignore_permissions=True)

	def test_editing_a_call_fact_by_hand_is_refused(self):
		call = self.make_call()
		call.duration = 999
		with self.assertRaises(frappe.PermissionError):
			call.save(ignore_permissions=True)

	def test_the_app_can_move_a_call_on(self):
		call = self.make_call()
		self.assertEqual(call_log.advance_call(call, "Completed")["status"], "Completed")

	def test_notes_and_outcome_can_still_be_edited(self):
		call = self.make_call()
		self.assertEqual(call_log.save_wrap_up(call, "Wants a quote")["notes"], "Wants a quote")

	def test_saving_the_form_unchanged_is_allowed(self):
		"""A form sends times back as text, which must not count as a change."""
		call = self.make_call()
		with app_write():
			call.start_time = now_datetime()
			call.save(ignore_permissions=True)
		call = frappe.get_doc(call.doctype, call.name)
		call.start_time = str(call.start_time)
		call.save(ignore_permissions=True)

	def test_administrator_deletes_both_copies_for_maintenance(self):
		call = self.make_call()
		frappe.delete_doc(call.doctype, call.name, ignore_permissions=True, force=True)
		self.assertFalse(frappe.db.exists(call.doctype, call.name))
		for doctype in ("Call Log", "CRM Call Log"):
			if frappe.db.table_exists(doctype):
				self.assertFalse(frappe.db.exists(doctype, call.name), doctype)
