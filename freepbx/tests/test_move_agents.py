import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_user
from freepbx.patches.v0_2 import move_agents_to_freepbx_telephony_agent as patch


class TestMoveAgents(FrappeTestCase):
	def test_move_agent_twice_keeps_one_record(self):
		user = make_user("moved@freepbx.test")
		patch.move_agent(user, " 9311 ", "old-secret")
		patch.move_agent(user, "9312", "other-secret")

		agents = frappe.get_all("FreePBX Telephony Agent", filters={"user": user}, pluck="name")
		self.assertEqual(len(agents), 1)
		agent = frappe.get_doc("FreePBX Telephony Agent", agents[0])
		self.assertEqual(agent.extension, "9311")
		self.assertEqual(agent.get_password("extension_password"), "old-secret")

	def test_execute_twice_copies_crm_agent(self):
		if not patch.has_old_fields():
			self.skipTest("CRM Telephony Agent has no FreePBX fields, so there is nothing to move")
		user = make_user("crm-agent@freepbx.test")
		frappe.get_doc(
			{
				"doctype": "CRM Telephony Agent",
				"user": user,
				"freepbx_extension": "9313",
				"freepbx_password": "crm-secret",
			}
		).insert()

		patch.execute()
		patch.execute()

		agent = frappe.get_doc("FreePBX Telephony Agent", {"user": user})
		self.assertEqual(agent.extension, "9313")
		self.assertEqual(agent.get_password("extension_password"), "crm-secret")
		self.assertEqual(frappe.db.count("FreePBX Telephony Agent", {"user": user}), 1)
