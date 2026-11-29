import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date, now_datetime

from freepbx.api.call_log import get_my_recent_calls
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_user
from freepbx.services.apps import is_erpnext_installed

ME = "recent-me@freepbx.test"
OTHER = "recent-other@freepbx.test"


def make_call(user: str, minutes_ago: int, status: str = "Completed", direction: str = "Outgoing", **values):
	call = frappe.get_doc(
		{
			"doctype": "Call Log",
			"id": "test-" + frappe.generate_hash(length=10),
			"type": direction,
			"status": status,
			"from": "9361" if direction == "Outgoing" else "0825550161",
			"to": "0825550161" if direction == "Outgoing" else "9361",
			"medium": "9361",
			"employee_user_id": user,
			"start_time": add_to_date(now_datetime(), minutes=-minutes_ago),
			**values,
		}
	)
	return call.insert(ignore_permissions=True).name


class TestGetMyRecentCalls(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise cls.skipTest(cls, "ERPNext is not installed")
		make_user(ME)
		make_user(OTHER)
		contact = frappe.get_doc(
			{"doctype": "Contact", "first_name": "Recent", "last_name": "Caller"}
		).insert()
		cls.outcome = frappe.get_all("Telephony Call Type", pluck="name", limit=1)
		cls.calls = [
			make_call(ME, minutes, links=[{"link_doctype": "Contact", "link_name": contact.name}])
			for minutes in range(1, 8)
		]
		cls.missed = make_call(ME, 0, status="No Answer", direction="Incoming")
		cls.with_outcome = make_call(ME, 30, type_of_call=cls.outcome[0] if cls.outcome else None)
		cls.others = make_call(OTHER, 0)

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_returns_only_the_session_users_calls_newest_first(self):
		frappe.set_user(ME)
		calls = get_my_recent_calls()
		self.assertEqual([call["name"] for call in calls], [self.missed, *self.calls[:4]])
		self.assertNotIn(self.others, [call["name"] for call in get_my_recent_calls(limit=20)])

	def test_shows_the_other_number_and_the_linked_person(self):
		frappe.set_user(ME)
		missed, outgoing = get_my_recent_calls(limit=2)
		self.assertEqual(missed["number"], "0825550161")
		self.assertEqual(missed["direction"], "Incoming")
		self.assertEqual(outgoing["number"], "0825550161")
		self.assertEqual(outgoing["title"], "Recent Caller")

	def test_marks_answered_calls_without_an_outcome(self):
		frappe.set_user(ME)
		calls = {call["name"]: call for call in get_my_recent_calls(limit=20)}
		self.assertTrue(calls[self.calls[0]]["needs_outcome"])
		self.assertFalse(calls[self.missed]["needs_outcome"])
		if self.outcome:
			self.assertFalse(calls[self.with_outcome]["needs_outcome"])

	def test_limit_is_capped(self):
		frappe.set_user(ME)
		self.assertEqual(len(get_my_recent_calls(limit=0)), 1)
		self.assertLessEqual(len(get_my_recent_calls(limit=500)), 20)
