import unittest
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.patches.v0_3 import copy_crm_call_logs_to_call_log
from freepbx.services.apps import is_crm_installed, is_erpnext_installed
from freepbx.tests.test_mirror import make_crm_call_log


def run_patch():
	frappe.flags.in_patch = True
	try:
		copy_crm_call_logs_to_call_log.execute()
	finally:
		frappe.flags.in_patch = False


class TestBackfill(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not (is_erpnext_installed() and is_crm_installed()):
			raise unittest.SkipTest("The backfill needs ERPNext and CRM")

	def make_old_crm_calls(self, count=2):
		"""CRM Call Logs from before the mirror, so they have no Call Log yet."""
		with patch("freepbx.services.mirror.is_erpnext_installed", return_value=False):
			calls = [make_crm_call_log(caller="Administrator") for _ in range(count)]
		frappe.db.set_value("CRM Call Log", calls[0].name, "creation", "2026-01-05 09:30:00")
		return [call.name for call in calls]

	def test_run_twice_makes_one_call_log_each(self):
		names = self.make_old_crm_calls()
		run_patch()
		run_patch()
		for name in names:
			self.assertEqual(frappe.db.count("Call Log", {"name": name}), 1)
		self.assertEqual(str(frappe.db.get_value("Call Log", names[0], "creation")), "2026-01-05 09:30:00")

	def test_existing_call_log_is_not_changed(self):
		names = self.make_old_crm_calls(1)
		run_patch()
		frappe.db.set_value("Call Log", names[0], "summary", "Edited in Desk", update_modified=False)
		modified = frappe.db.get_value("Call Log", names[0], "modified")
		run_patch()
		self.assertEqual(
			frappe.db.get_value("Call Log", names[0], ["summary", "modified"]), ("Edited in Desk", modified)
		)

	def test_a_link_to_a_deleted_contact_does_not_stop_the_backfill(self):
		name = self.make_old_crm_calls(1)[0]
		crm_call = frappe.get_doc("CRM Call Log", name)
		crm_call.append("links", {"link_doctype": "Contact", "link_name": "Deleted Contact (test)"})
		crm_call.db_update_all()
		run_patch()
		self.assertTrue(frappe.db.exists("Call Log", name))
