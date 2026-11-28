import json

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.api import call_log
from freepbx.api.softphone import get_transfer_targets
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user
from freepbx.services.apps import is_erpnext_installed

ME = "transfer-me@freepbx.test"
MARIA = "transfer-maria@freepbx.test"
OFF = "transfer-off@freepbx.test"


class TestTransferTargets(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_agent(ME, "9361")
		make_agent(MARIA, "9362")
		make_agent(OFF, "9363")
		frappe.db.set_value("FreePBX Telephony Agent", OFF, "enabled", 0)
		settings = frappe.get_single("FreePBX Settings")
		settings.set("transfer_targets", [{"label": "Sales queue", "number": "600"}])
		settings.save()

	def tearDown(self):
		frappe.set_user("Administrator")

	def get_colleagues(self):
		frappe.set_user(ME)
		return {row["extension"]: row for row in get_transfer_targets()["colleagues"]}

	def test_lists_ring_groups_and_other_enabled_agents(self):
		frappe.set_user(ME)
		targets = get_transfer_targets()
		self.assertEqual(targets["ring_groups"], [{"label": "Sales queue", "number": "600"}])
		colleagues = self.get_colleagues()
		self.assertIn("9362", colleagues)
		self.assertNotIn("9361", colleagues, "the user is not offered to themselves")
		self.assertNotIn("9363", colleagues, "a disabled agent is not offered")
		self.assertNotIn("secret", json.dumps(targets))
		self.assertEqual(set(colleagues["9362"]), {"name", "extension", "status"})

	def test_status_shows_away_and_on_a_call(self):
		self.assertEqual(self.get_colleagues()["9362"]["status"], "Available")
		frappe.db.set_value("FreePBX Telephony Agent", MARIA, "availability", "Away")
		self.assertEqual(self.get_colleagues()["9362"]["status"], "Away")
		if not is_erpnext_installed():
			return
		frappe.set_user(MARIA)
		call_log.update_call(call_log.start_call("0825550142", "Outgoing")["name"], "In Progress")
		self.assertEqual(self.get_colleagues()["9362"]["status"], "On a call")

	def test_user_without_an_extension_is_refused(self):
		frappe.set_user(make_user("transfer-nobody@freepbx.test"))
		with self.assertRaises(frappe.PermissionError):
			get_transfer_targets()

	def test_number_must_be_digits(self):
		settings = frappe.get_single("FreePBX Settings")
		settings.set("transfer_targets", [{"label": "Bad", "number": "sip:600"}])
		with self.assertRaises(frappe.ValidationError):
			settings.save()
