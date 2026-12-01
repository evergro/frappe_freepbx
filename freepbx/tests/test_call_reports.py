from datetime import datetime

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate

from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent
from freepbx.freepbx.report.calls_by_hour import calls_by_hour
from freepbx.freepbx.report.calls_per_agent import calls_per_agent
from freepbx.services.apps import is_erpnext_installed
from freepbx.tests.test_recent_calls import make_call

AGENT = "reports-agent@freepbx.test"


def hour_row(hour: int, direction: str, status: str) -> dict:
	return {"type": direction, "status": status, "start_time": datetime(2026, 12, 1, hour, 15)}


class TestCallsByHour(FrappeTestCase):
	def test_each_call_counts_in_the_hour_it_started(self):
		rows = calls_by_hour.get_rows(
			[
				hour_row(8, "Incoming", "Completed"),
				hour_row(8, "Incoming", "No Answer"),
				hour_row(8, "Outgoing", "Completed"),
				hour_row(14, "Outgoing", "Busy"),
			]
		)
		self.assertEqual(len(rows), 24)
		self.assertEqual(
			rows[8], {"hour": "08:00", "calls": 3, "incoming": 2, "outgoing": 1, "answered": 2, "missed": 1}
		)
		self.assertEqual((rows[14]["outgoing"], rows[14]["missed"]), (1, 0))
		self.assertEqual(sum(row["calls"] for row in rows), 4)

	def test_the_chart_stacks_incoming_and_outgoing_by_hour(self):
		_columns, _rows, _message, chart = calls_by_hour.execute(
			{"from_date": nowdate(), "to_date": nowdate()}
		)
		self.assertEqual(chart["data"]["labels"][:2], ["00", "01"])
		self.assertEqual([dataset["name"] for dataset in chart["data"]["datasets"]], ["Incoming", "Outgoing"])


class TestCallsPerAgent(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise cls.skipTest(cls, "ERPNext is not installed")
		make_agent(AGENT, "9371")
		make_call(AGENT, 30, direction="Incoming", duration=40, **{"from": "0719990101"})
		make_call(AGENT, 20, status="No Answer", direction="Incoming", **{"from": "0719990102"})
		make_call(AGENT, 10, direction="Outgoing", duration=80, recording_url="/x", **{"to": "0719990103"})

	def test_one_row_per_user_with_their_counts(self):
		_columns, rows, _message, chart = calls_per_agent.execute(
			{"from_date": nowdate(), "to_date": nowdate()}
		)
		row = next(row for row in rows if row["user"] == AGENT)
		self.assertEqual(
			{
				key: row[key]
				for key in (
					"extension",
					"availability",
					"calls",
					"incoming",
					"outgoing",
					"answered",
					"missed",
					"not_called_back",
					"average_talk_time",
					"talk_time",
					"recordings",
				)
			},
			{
				"extension": "9371",
				"availability": "Available",
				"calls": 3,
				"incoming": 2,
				"outgoing": 1,
				"answered": 2,
				"missed": 1,
				"not_called_back": 1,
				"average_talk_time": 60,
				"talk_time": 120,
				"recordings": 1,
			},
		)
		self.assertIn(row["full_name"], chart["data"]["labels"])

	def test_a_user_who_is_not_a_manager_is_refused(self):
		frappe.set_user(AGENT)
		try:
			self.assertRaises(frappe.PermissionError, calls_per_agent.execute, {})
			self.assertRaises(frappe.PermissionError, calls_by_hour.execute, {})
		finally:
			frappe.set_user("Administrator")
