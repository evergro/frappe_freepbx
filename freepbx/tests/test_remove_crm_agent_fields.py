import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.patches.v0_2 import remove_crm_agent_fields as patch
from freepbx.services.apps import is_crm_installed


class TestRemoveCrmAgentFields(FrappeTestCase):
	def setUp(self):
		if not is_crm_installed():
			self.skipTest("CRM is not installed")

	def test_custom_fields_are_gone_after_migrate(self):
		for fieldname in patch.OLD_FIELDS:
			self.assertFalse(frappe.db.exists("Custom Field", f"{patch.OLD_DOCTYPE}-{fieldname}"))

	def test_old_passwords_are_gone(self):
		self.assertFalse(
			frappe.db.exists("__Auth", {"doctype": patch.OLD_DOCTYPE, "fieldname": "freepbx_password"})
		)

	def test_running_again_changes_nothing(self):
		patch.execute()
		self.assertFalse(frappe.db.exists("Custom Field", f"{patch.OLD_DOCTYPE}-freepbx_extension"))

	def test_validation_hook_is_gone(self):
		self.assertNotIn("CRM Telephony Agent", frappe.get_hooks("doc_events"))
