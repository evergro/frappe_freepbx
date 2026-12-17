"""Each Calls card shows the number of records in the list it opens (spec 012)."""

import os

import frappe
from frappe.desk.doctype.number_card.number_card import get_result
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from freepbx.api import dashboard
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_user
from freepbx.freepbx.report.missed_calls_to_return.missed_calls_to_return import execute
from freepbx.services.apps import is_erpnext_installed
from freepbx.tests.test_recent_calls import make_call

STAFF = "dashboard-lists@freepbx.test"
CARD_FOLDER = frappe.get_app_path("freepbx", "freepbx", "number_card")


def get_shipped_cards() -> list[dict]:
	cards = []
	for folder in sorted(os.listdir(CARD_FOLDER)):
		path = os.path.join(CARD_FOLDER, folder, f"{folder}.json")
		if os.path.exists(path):
			with open(path) as file:
				cards.append(frappe.parse_json(file.read()))
	return cards


def get_list_values(card) -> list:
	"""The records the card's filters open in the list view."""
	fields = ["name"] + ([card.aggregate_function_based_on] if card.function == "Sum" else [])
	return frappe.get_list(
		card.document_type, filters=frappe.parse_json(card.filters_json), fields=fields, limit_page_length=0
	)


class TestCardsMatchTheirLists(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise cls.skipTest(cls, "ERPNext is not installed")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def make_test_records(self):
		make_user(STAFF)
		make_call(STAFF, 1, direction="Incoming", duration=30)
		make_call(STAFF, 1, status="No Answer", direction="Incoming", **{"from": "0719991001"})
		make_call(STAFF, 1, status="Busy", direction="Incoming", **{"from": "0719991002"})
		make_call(STAFF, 1, direction="Outgoing", duration=60, recording_url="/recording/test")
		make_call(STAFF, 60 * 24 * 40)
		make_call(STAFF, 1, id="ai-" + frappe.generate_hash(length=8), custom_ai_cost=0.25)
		frappe.log_error(title="FreePBX call history sync failed at linkedid list-test")
		frappe.log_error(title="Something else failed")

	def test_every_document_type_card_equals_its_list(self):
		self.make_test_records()
		names = [card["name"] for card in get_shipped_cards() if card["type"] == "Document Type"]
		self.assertEqual(len(names), 15)
		for name in names:
			card = self.get_card(name)
			rows = get_list_values(card)
			if card.function == "Count":
				expected = len(rows)
			else:
				expected = sum(flt(row[card.aggregate_function_based_on]) for row in rows)
			number = get_result(card.as_dict(), card.filters_json)
			self.assertEqual(number, expected, card.name)

	def test_the_test_records_move_the_cards_they_belong_to(self):
		cards = ("Calls today", "Missed today", "Recordings this month", "AI calls this month")
		before = {card: self.count(card) for card in cards}
		self.make_test_records()
		moved = {card: self.count(card) - before[card] for card in cards}
		self.assertEqual(
			moved,
			{
				"Calls today": 5,
				"Missed today": 2,
				"Recordings this month": 1,
				"AI calls this month": 1,
			},
		)

	def test_sync_errors_card_counts_the_error_log_list_it_opens(self):
		before = dashboard.get_sync_errors_today()["value"]
		self.make_test_records()
		card = dashboard.get_sync_errors_today()
		options = card["route_options"]
		self.assertEqual(card["route"], ["List", "Error Log"])
		self.assertEqual(options["creation"], ["Timespan", "today"])
		listed = frappe.get_list(
			"Error Log",
			filters=[["method", "like", options["method"][1]], ["creation", "Timespan", "today"]],
			pluck="name",
			limit_page_length=0,
		)
		self.assertEqual(card["value"], len(listed))
		self.assertEqual(card["value"], before + 1)

	def test_not_called_back_sums_the_rows_of_the_report_it_opens(self):
		self.make_test_records()
		card = self.get_card("Not called back")
		self.assertEqual(card.type, "Report")
		self.assertEqual(card.report_name, "Missed Calls to Return")
		filters = frappe.parse_json(card.filters_json)
		_columns, rows = execute(filters)
		self.assertGreaterEqual(len(rows), 2)
		self.assertEqual(sum(row["waiting"] for row in rows), len(rows))

	def test_average_cards_open_the_calls_they_average(self):
		self.make_test_records()
		for method, minimum_status in (
			(dashboard.get_average_talk_time, "Completed"),
			(dashboard.get_average_answer_time, "Completed"),
		):
			result = method()
			self.assertEqual(result["route"], ["List", "Call Log"])
			options = result["route_options"]
			self.assertEqual(options["start_time"], ["Timespan", "this week"])
			self.assertEqual(options["status"], minimum_status)
			filters = [["Call Log", "start_time", "Timespan", "this week", False]]
			filters += [
				["Call Log", key, "=", value, False] for key, value in options.items() if key != "start_time"
			]
			self.assertGreaterEqual(len(frappe.get_list("Call Log", filters=filters, pluck="name")), 1)

	def test_the_average_talk_time_is_the_mean_of_its_list(self):
		self.make_test_records()
		options = dashboard.get_average_talk_time()["route_options"]
		filters = [["start_time", "Timespan", "this week"], ["status", "=", options["status"]]]
		durations = frappe.get_list("Call Log", filters=filters, pluck="duration", limit_page_length=0)
		expected = dashboard.format_seconds(sum(d or 0 for d in durations) / len(durations))
		self.assertEqual(dashboard.get_average_talk_time()["value"], expected)

	def get_card(self, name):
		return frappe.get_doc("Number Card", name)

	def count(self, name) -> int:
		card = self.get_card(name)
		return int(get_result(card.as_dict(), card.filters_json))


class TestShippedCardsAreOnTheSite(FrappeTestCase):
	def test_every_shipped_card_matches_the_site(self):
		# migrate only reloads a JSON whose `modified` is newer, so a forgotten bump leaves an old card
		for shipped in get_shipped_cards():
			name = shipped["name"]
			site = frappe.get_doc("Number Card", name)
			for fieldname in (
				"type",
				"document_type",
				"function",
				"method",
				"report_name",
				"report_field",
				"label",
			):
				self.assertEqual(site.get(fieldname) or None, shipped.get(fieldname), f"{name}.{fieldname}")
			site_filters = frappe.parse_json(site.filters_json or "[]")
			self.assertEqual(site_filters, frappe.parse_json(shipped.get("filters_json") or "[]"), name)

	def test_the_only_custom_cards_are_the_ones_that_cannot_be_filtered(self):
		custom = frappe.get_all(
			"Number Card", {"module": "FreePBX", "type": "Custom"}, pluck="name", order_by="name asc"
		)
		self.assertEqual(
			custom,
			[
				"Average answer time this week",
				"Average talk time this week",
				"Last call sync",
				"Sync errors today",
			],
		)
