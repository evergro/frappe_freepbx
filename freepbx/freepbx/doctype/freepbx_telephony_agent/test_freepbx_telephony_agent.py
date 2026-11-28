import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx import hooks

AGENT_ROLE = "FreePBX Agent"


def make_user(email: str) -> str:
	if not frappe.db.exists("User", email):
		frappe.get_doc({"doctype": "User", "email": email, "first_name": email.split("@")[0]}).insert()
	return email


def make_agent(user: str, extension: str, enabled: int = 1):
	return frappe.get_doc(
		{
			"doctype": "FreePBX Telephony Agent",
			"user": make_user(user),
			"extension": extension,
			"extension_password": "secret",
			"enabled": enabled,
		}
	).insert()


class TestFreePBXTelephonyAgent(FrappeTestCase):
	def test_requires_only_frappe(self):
		self.assertEqual(hooks.required_apps, ["frappe"])

	def test_refuses_bad_extensions(self):
		for extension in ("30a", "1", "123456789"):
			with self.subTest(extension=extension), self.assertRaises(frappe.ValidationError):
				make_agent(f"bad-{extension}@freepbx.test", extension)

	def test_refuses_duplicate_extension(self):
		make_agent("first@freepbx.test", "9301")
		with self.assertRaises(frappe.ValidationError):
			make_agent("second@freepbx.test", "9301")

	def test_saves_good_extension_and_adds_role(self):
		agent = make_agent("good@freepbx.test", " 9302 ")
		self.assertEqual(agent.extension, "9302")
		self.assertEqual(agent.get_password("extension_password"), "secret")
		self.assertIn(AGENT_ROLE, frappe.get_roles("good@freepbx.test"))

	def test_disabled_agent_gets_no_role(self):
		make_agent("off@freepbx.test", "9303", enabled=0)
		self.assertNotIn(AGENT_ROLE, frappe.get_roles("off@freepbx.test"))

	def test_agent_reads_only_own_record(self):
		make_agent("reader@freepbx.test", "9304")
		make_agent("other@freepbx.test", "9305")
		frappe.set_user("reader@freepbx.test")
		try:
			names = frappe.get_list("FreePBX Telephony Agent", pluck="name")
			self.assertEqual(names, ["reader@freepbx.test"])
			self.assertFalse(frappe.has_permission("FreePBX Telephony Agent", doc="other@freepbx.test"))
		finally:
			frappe.set_user("Administrator")

	def test_adds_role_to_user_holding_a_missing_role(self):
		user = make_user("stale-role@freepbx.test")
		frappe.get_doc(
			{
				"doctype": "Has Role",
				"parent": user,
				"parenttype": "User",
				"parentfield": "roles",
				"role": "Removed App Role",
			}
		).db_insert()
		make_agent(user, "9306")
		self.assertIn(AGENT_ROLE, frappe.get_roles(user))
