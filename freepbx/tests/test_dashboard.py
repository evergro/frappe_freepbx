import frappe
from frappe.desk.desktop import get_workspace_sidebar_items
from frappe.desk.doctype.number_card.number_card import get_result
from frappe.tests.utils import FrappeTestCase

from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_user
from freepbx.services.apps import is_erpnext_installed
from freepbx.tests.test_recent_calls import make_call

MANAGER = "dashboard-manager@freepbx.test"
STAFF = "dashboard-staff@freepbx.test"


def make_user_with_role(email: str, role: str) -> str:
	user = frappe.get_doc("User", make_user(email))
	user.add_roles(role)
	return email


def count(card: str) -> int:
	doc = frappe.get_doc("Number Card", card)
	return int(get_result(doc.as_dict(), doc.filters_json))


class TestCallsWorkspace(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise cls.skipTest(cls, "ERPNext is not installed")
		make_user_with_role(MANAGER, "FreePBX Manager")
		make_user_with_role(STAFF, "FreePBX Agent")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_today_cards_count_the_calls_made_today(self):
		cards = ("Calls today", "Incoming today", "Outgoing today", "Answered today", "Missed today")
		before = {card: count(card) for card in cards}
		make_call(STAFF, 1, direction="Incoming")
		make_call(STAFF, 1, status="No Answer", direction="Incoming")
		make_call(STAFF, 1, status="Canceled", direction="Incoming")
		make_call(STAFF, 1, status="No Answer", direction="Outgoing")
		make_call(STAFF, 60 * 24 * 40)
		after = {card: count(card) - before[card] for card in cards}
		self.assertEqual(
			after,
			{
				"Calls today": 4,
				"Incoming today": 3,
				"Outgoing today": 1,
				"Answered today": 1,
				"Missed today": 2,
			},
		)

	def test_recordings_card_counts_calls_with_a_recording(self):
		before = count("Recordings this month")
		make_call(STAFF, 1, recording_url="/api/method/freepbx.api.recording.get_recording?call_id=x")
		make_call(STAFF, 1)
		self.assertEqual(count("Recordings this month"), before + 1)

	def test_a_manager_without_system_manager_reads_the_cards(self):
		frappe.set_user(MANAGER)
		for card in frappe.get_all("Number Card", {"module": "FreePBX"}, pluck="name"):
			self.assertTrue(frappe.has_permission("Number Card", doc=card), card)
		self.assertGreaterEqual(count("Calls this week"), 0)

	def test_only_managers_see_the_workspace(self):
		frappe.set_user(MANAGER)
		self.assertIn("Calls", [page.name for page in get_workspace_sidebar_items()["pages"]])
		frappe.set_user(STAFF)
		self.assertNotIn("Calls", [page.name for page in get_workspace_sidebar_items()["pages"]])

	def test_the_site_has_the_workspace_the_app_ships(self):
		# migrate only reloads a JSON whose `modified` is newer, so a forgotten bump leaves an old page
		path = frappe.get_app_path("freepbx", "freepbx", "workspace", "calls", "calls.json")
		with open(path) as file:
			shipped = frappe.parse_json(file.read())
		workspace = frappe.get_doc("Workspace", "Calls")
		self.assertEqual(workspace.content, shipped.content)
		shipped_charts = [chart["chart_name"] for chart in shipped.charts]
		self.assertEqual([chart.chart_name for chart in workspace.charts], shipped_charts)
		for chart in shipped_charts:
			self.assertTrue(frappe.db.exists("Dashboard Chart", chart), chart)


class TestRenameModuleDef(FrappeTestCase):
	def test_module_def_matches_the_doctypes_and_runs_twice(self):
		from freepbx.patches.v0_4.rename_module_def import execute

		frappe.db.sql("update `tabModule Def` set name = 'Freepbx' where name = 'FreePBX'")
		execute()
		execute()
		names = frappe.db.sql("select name from `tabModule Def` where app_name = 'freepbx'", pluck=True)
		self.assertEqual(names, ["FreePBX"])
