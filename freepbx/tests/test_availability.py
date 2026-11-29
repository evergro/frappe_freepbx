import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from freepbx.api.softphone import get_sip_config, set_availability
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user
from freepbx.services.availability import on_login

AGENT = "FreePBX Telephony Agent"
ME = "away-me@freepbx.test"
OTHER = "away-other@freepbx.test"


class TestSetAvailability(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.db.set_single_value("FreePBX Settings", {"enabled": 1, "pbx_domain": "pbx.example.test"})
		make_agent(ME, "9371")
		make_agent(OTHER, "9372")

	def setUp(self):
		for user in (ME, OTHER):
			frappe.db.set_value(AGENT, user, {"availability": "Available", "availability_reset_on": None})

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_changes_only_the_session_users_agent(self):
		frappe.set_user(ME)
		self.assertEqual(set_availability("Away"), {"availability": "Away"})
		self.assertEqual(frappe.db.get_value(AGENT, ME, "availability"), "Away")
		self.assertEqual(frappe.db.get_value(AGENT, OTHER, "availability"), "Available")

	def test_refuses_any_other_status(self):
		frappe.set_user(ME)
		with self.assertRaises(frappe.ValidationError):
			set_availability("Busy")
		self.assertEqual(frappe.db.get_value(AGENT, ME, "availability"), "Available")

	def test_user_without_an_agent_is_refused(self):
		frappe.set_user(make_user("away-no-agent@freepbx.test"))
		with self.assertRaises(frappe.PermissionError):
			set_availability("Away")

	def test_sip_config_sends_the_codes_and_the_status(self):
		frappe.db.set_value(AGENT, ME, "availability", "Away")
		frappe.set_user(ME)
		config = get_sip_config()
		self.assertEqual(config["availability"], "Away")
		self.assertEqual(
			(config["dnd_on_code"], config["dnd_off_code"], config["dnd_toggle_code"]), ("*78", "*79", "*76")
		)

	def test_reset_is_given_once_a_day(self):
		frappe.set_user(ME)
		self.assertTrue(get_sip_config()["reset_availability"])
		self.assertFalse(get_sip_config()["reset_availability"])
		frappe.db.set_value(AGENT, ME, "availability_reset_on", add_days(today(), -1))
		self.assertTrue(get_sip_config()["reset_availability"])

	def test_login_gives_a_new_reset(self):
		frappe.db.set_value(AGENT, ME, "availability_reset_on", today())
		frappe.db.set_value(AGENT, OTHER, "availability_reset_on", today())
		on_login(frappe._dict(user=ME))
		self.assertIsNone(frappe.db.get_value(AGENT, ME, "availability_reset_on"))
		self.assertEqual(str(frappe.db.get_value(AGENT, OTHER, "availability_reset_on")), today())

	def test_login_without_an_agent_does_nothing(self):
		on_login(frappe._dict(user="away-no-agent@freepbx.test"))


class TestDndCodes(FrappeTestCase):
	def test_codes_allow_only_digits_star_and_hash(self):
		settings = frappe.get_single("FreePBX Settings")
		settings.dnd_on_code = "*78; drop"
		with self.assertRaises(frappe.ValidationError):
			settings.validate_dnd_codes()
		settings.dnd_on_code = " *78 "
		settings.validate_dnd_codes()
		self.assertEqual(settings.dnd_on_code, "*78")


class TestSetDndCodesPatch(FrappeTestCase):
	def test_replaces_the_old_toggle_defaults_and_keeps_a_chosen_code(self):
		from freepbx.patches.v0_2.set_dnd_codes import execute

		frappe.db.set_single_value("FreePBX Settings", {"dnd_on_code": "*76", "dnd_off_code": "*77"})
		execute()
		self.assertEqual(frappe.db.get_single_value("FreePBX Settings", "dnd_on_code"), "*78")
		self.assertEqual(frappe.db.get_single_value("FreePBX Settings", "dnd_off_code"), "*79")

		frappe.db.set_single_value("FreePBX Settings", "dnd_on_code", "*90")
		execute()
		self.assertEqual(frappe.db.get_single_value("FreePBX Settings", "dnd_on_code"), "*90")
