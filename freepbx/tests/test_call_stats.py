from datetime import datetime, timedelta

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

from freepbx.api import dashboard
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_user
from freepbx.services.apps import is_erpnext_installed
from freepbx.services.call_stats import get_answer_seconds, get_calls_to_return, get_summary
from freepbx.tests.test_recent_calls import make_call

STAFF = "stats-staff@freepbx.test"
NOBODY = "stats-nobody@freepbx.test"
NOON = datetime(2026, 12, 1, 12, 0, 0)


def call(number: str, minutes_ago: int, status: str = "No Answer", direction: str = "Incoming"):
	side = "from" if direction == "Incoming" else "to"
	return make_call(STAFF, minutes_ago, status=status, direction=direction, **{side: number})


def row(name="cdr-1-305", direction="Incoming", status="Completed", **values) -> dict:
	return {
		"name": name,
		"type": direction,
		"status": status,
		"start_time": NOON,
		"end_time": NOON + timedelta(seconds=70),
		"duration": 60,
		"creation": NOON - timedelta(seconds=4),
		"recording_url": None,
		**values,
	}


class TestAnswerAndTalkTime(FrappeTestCase):
	def test_a_cdr_call_rang_for_its_length_less_the_talk(self):
		self.assertEqual(get_answer_seconds(row()), 10)

	def test_a_browser_call_rang_from_its_record_to_the_answer(self):
		self.assertEqual(get_answer_seconds(row(name="fpbx-abc")), 4)

	def test_no_answer_time_for_outgoing_missed_or_copied_calls(self):
		self.assertIsNone(get_answer_seconds(row(direction="Outgoing")))
		self.assertIsNone(get_answer_seconds(row(status="No Answer")))
		self.assertIsNone(get_answer_seconds(row(name="3e8c1a2b4d")))

	def test_summary_counts_and_averages(self):
		calls = [
			row(),
			row(name="fpbx-a", duration=30, recording_url="/x"),
			row(name="cdr-2-305", status="No Answer", duration=0),
			row(name="cdr-3-305", direction="Outgoing", duration=90),
		]
		summary = get_summary(calls)
		self.assertEqual(
			{key: summary[key] for key in ("calls", "incoming", "outgoing", "answered", "missed")},
			{"calls": 4, "incoming": 3, "outgoing": 1, "answered": 3, "missed": 1},
		)
		self.assertEqual(summary["average_answer_time"], 7)
		self.assertEqual(summary["average_talk_time"], 60)
		self.assertEqual(summary["talk_time"], 180)
		self.assertEqual(summary["recordings"], 1)


class TestCallsToReturn(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise cls.skipTest(cls, "ERPNext is not installed")
		make_user(STAFF)

	def tearDown(self):
		frappe.set_user("Administrator")

	def get_waiting(self) -> dict:
		since = add_to_date(now_datetime(), days=-1)
		return {row["number"]: row for row in get_calls_to_return(since)}

	def test_a_missed_call_with_no_later_call_is_waiting(self):
		name = call("0719990001", 30)
		waiting = self.get_waiting()["0719990001"]
		self.assertEqual((waiting["missed_calls"], waiting["call"], waiting["user"]), (1, name, STAFF))

	def test_two_missed_calls_from_one_number_count_once(self):
		call("0719990002", 40)
		call("+27 71 999 0002", 20, status="Canceled")
		rows = [row for row in get_calls_to_return(add_days(nowdate(), -1)) if row["number"].endswith("0002")]
		self.assertEqual([row["missed_calls"] for row in rows], [2])

	def test_an_outgoing_call_or_an_answered_call_back_clears_it(self):
		call("0719990003", 40)
		call("0719990003", 10, status="No Answer", direction="Outgoing")
		call("0719990004", 40)
		call("0719990004", 10, status="Completed")
		call("0719990005", 40)
		call("0719990005", 10, status="No Answer")
		waiting = self.get_waiting()
		self.assertNotIn("0719990003", waiting)
		self.assertNotIn("0719990004", waiting)
		self.assertIn("0719990005", waiting)

	def test_a_missed_call_after_the_call_back_waits_again(self):
		call("0719990006", 50)
		call("0719990006", 40, status="Completed", direction="Outgoing")
		call("0719990006", 10)
		self.assertEqual(self.get_waiting()["0719990006"]["missed_calls"], 1)

	def test_withheld_and_old_calls_are_left_out(self):
		call("Anonymous", 10)
		call("0719990007", 60 * 24 * 3)
		waiting = self.get_waiting()
		self.assertNotIn("Anonymous", waiting)
		self.assertNotIn("0719990007", waiting)

	def test_the_report_lists_the_number_with_its_person(self):
		from freepbx.freepbx.report.missed_calls_to_return.missed_calls_to_return import execute

		contact = frappe.get_doc(
			{"doctype": "Contact", "first_name": "Stats", "last_name": "Caller"}
		).insert()
		make_call(
			STAFF,
			10,
			status="No Answer",
			direction="Incoming",
			links=[{"link_doctype": "Contact", "link_name": contact.name}],
			**{"from": "0719990009"},
		)
		_columns, rows = execute({"days": 1})
		row = next(row for row in rows if row["number"] == "0719990009")
		self.assertEqual((row["link_doctype"], row["link_name"]), ("Contact", contact.name))


class TestDashboardCards(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def test_sync_card_counts_minutes_since_the_last_run(self):
		frappe.db.set_single_value("FreePBX Settings", "cdr_sync_enabled", 0)
		self.assertEqual(dashboard.get_last_sync()["value"], 0)
		frappe.db.set_single_value("FreePBX Settings", {"cdr_sync_enabled": 1, "last_cdr_sync": None})
		self.assertEqual(dashboard.get_last_sync()["value"], 0)
		frappe.db.set_single_value(
			"FreePBX Settings", "last_cdr_sync", add_to_date(now_datetime(), minutes=-3)
		)
		card = dashboard.get_last_sync()
		self.assertEqual(card["value"], 3)
		self.assertEqual(card["route"], ["Form", "FreePBX Settings"])

	def test_averages_are_whole_seconds(self):
		card = dashboard.get_average_talk_time()
		self.assertEqual(card["route"], ["List", "Call Log"])
		self.assertEqual(card["route_options"]["status"], "Completed")
		self.assertEqual(dashboard.get_calls_list_card(73.4, [])["value"], 73)
		self.assertEqual(dashboard.get_calls_list_card(None, [])["value"], 0)

	def test_every_custom_card_returns_a_number_and_a_valid_fieldtype(self):
		# Desk runs a Custom card's value through shorten_number, which throws on text
		valid_fieldtypes = {"Int", "Float", "Currency", "Percent"}
		cards = frappe.get_all(
			"Number Card", filters={"type": "Custom", "module": "FreePBX"}, fields=["method"], order_by="name"
		)
		self.assertGreaterEqual(len(cards), 4)
		for card in cards:
			result = frappe.get_attr(card.method)()
			self.assertIsInstance(result["value"], (int, float), card.method)
			self.assertNotIsInstance(result["value"], bool, card.method)
			self.assertIn(result["fieldtype"], valid_fieldtypes, card.method)

	def test_a_user_who_is_not_a_manager_is_refused(self):
		frappe.set_user(make_user(NOBODY))
		for method in (
			dashboard.get_average_answer_time,
			dashboard.get_average_talk_time,
			dashboard.get_last_sync,
		):
			self.assertRaises(frappe.PermissionError, method)
