import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.api.softphone import get_sip_config
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user


class TestGetSipConfig(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.db.set_single_value("FreePBX Settings", {"enabled": 1, "pbx_domain": "pbx.example.test"})
		make_agent("caller@freepbx.test", "9321")
		make_agent("someone-else@freepbx.test", "9322")

	def setUp(self):
		frappe.db.set_value("FreePBX Telephony Agent", "caller@freepbx.test", "enabled", 1)

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_returns_only_own_extension(self):
		frappe.set_user("caller@freepbx.test")
		config = get_sip_config()
		self.assertTrue(config["configured"])
		self.assertEqual(config["extension"], "9321")
		self.assertEqual(config["password"], "secret")
		self.assertEqual(config["domain"], "pbx.example.test")

	def test_user_without_agent_is_not_configured(self):
		frappe.set_user(make_user("no-agent@freepbx.test"))
		self.assertEqual(get_sip_config(), {"configured": False})

	def test_disabled_agent_is_not_configured(self):
		frappe.db.set_value("FreePBX Telephony Agent", "caller@freepbx.test", "enabled", 0)
		frappe.set_user("caller@freepbx.test")
		self.assertEqual(get_sip_config(), {"configured": False})

	def test_old_path_still_works(self):
		from freepbx import api

		self.assertIs(api.get_sip_config, get_sip_config)
