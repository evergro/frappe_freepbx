import json
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.services import ai_call_session, ai_receptionist, openai_realtime
from freepbx.services.apps import is_erpnext_installed
from freepbx.tests.test_ai_receptionist import make_event, save_settings

RATES = SimpleNamespace(
	input_cost_per_million=10, cached_input_cost_per_million=0.3, output_cost_per_million=20
)
SETTINGS = SimpleNamespace(
	assistant_name="Thandi",
	handoff_number="900",
	model="m",
	voice="marin",
	instructions="Help.",
	**RATES.__dict__,
)


def make_response(*calls, usage=None) -> dict:
	output = [
		{"type": "function_call", "name": name, "call_id": f"c{i}", "arguments": json.dumps(arguments)}
		for i, (name, arguments) in enumerate(calls)
	]
	return {"type": "response.done", "response": {"output": output, "usage": usage or {}}}


class TestCost(FrappeTestCase):
	def test_cost_prices_fresh_cached_and_output_tokens(self):
		usage = {
			"input_tokens": 1_000_000,
			"input_token_details": {"cached_tokens": 400_000},
			"output_token_details": {"audio_tokens": 100_000, "text_tokens": 50_000},
		}
		self.assertAlmostEqual(openai_realtime.get_cost(usage, RATES), 6 + 0.12 + 3)

	def test_an_empty_usage_costs_nothing(self):
		self.assertEqual(openai_realtime.get_cost({}, RATES), 0)


class TestRequests(FrappeTestCase):
	def test_accept_offers_hand_off_only_when_somebody_is_in(self):
		open_hours = openai_realtime.get_accept_payload(SETTINGS, True)
		closed = openai_realtime.get_accept_payload(SETTINGS, False)
		self.assertEqual([t["name"] for t in open_hours["tools"]], ["transfer_to_person", "take_message"])
		self.assertEqual([t["name"] for t in closed["tools"]], ["take_message"])
		self.assertIn("take a message", closed["instructions"])
		self.assertEqual(open_hours["audio"], {"output": {"voice": "marin"}})

	def test_reject_sends_486_so_the_pbx_moves_on(self):
		with patch.object(openai_realtime, "post") as post:
			openai_realtime.reject_call("rtc_1", "sk-test")
		post.assert_called_once_with("calls/rtc_1/reject", "sk-test", {"status_code": 486})

	def test_a_refused_request_raises(self):
		with patch("freepbx.services.openai_realtime.requests.post") as post:
			post.return_value = SimpleNamespace(ok=False, status_code=401)
			with self.assertRaises(frappe.ValidationError):
				openai_realtime.post("calls/rtc_1/accept", "sk-test", {})


class TestSessionEvents(FrappeTestCase):
	def make_state(self, can_transfer=True):
		return ai_call_session.get_new_state("rtc_1", "ai-rtc_1", "overflow", can_transfer)

	def test_transcript_lines_keep_the_speaker(self):
		state = self.make_state()
		ai_call_session.handle_event(
			state,
			{"type": "conversation.item.input_audio_transcription.completed", "transcript": " Hello "},
			SETTINGS,
		)
		ai_call_session.handle_event(
			state, {"type": "response.output_audio_transcript.done", "transcript": "Hi there"}, SETTINGS
		)
		self.assertEqual(state["lines"], ["Caller: Hello", "Thandi: Hi there"])

	def test_each_response_adds_its_cost(self):
		state = self.make_state()
		usage = {"input_tokens": 100_000}
		for _ in range(2):
			ai_call_session.handle_event(state, make_response(usage=usage), SETTINGS)
		self.assertAlmostEqual(state["cost"], 2.0)

	def test_transfer_refers_the_call_to_the_hand_off_number(self):
		state = self.make_state()
		settings = SimpleNamespace(**SETTINGS.__dict__, get_password=lambda field: "sk-test")
		with (
			patch.object(openai_realtime, "refer_call") as refer,
			patch.object(frappe.db, "get_single_value", return_value="pbx.example"),
		):
			replies = ai_call_session.handle_event(state, make_response(("transfer_to_person", {})), settings)
		refer.assert_called_once_with("rtc_1", "sk-test", "sip:900@pbx.example")
		self.assertTrue(state["transferred"])
		self.assertEqual(len(replies), 2)

	def test_transfer_is_refused_when_nobody_is_in(self):
		state = self.make_state(can_transfer=False)
		with patch.object(openai_realtime, "refer_call") as refer:
			replies = ai_call_session.handle_event(state, make_response(("transfer_to_person", {})), SETTINGS)
		refer.assert_not_called()
		self.assertIn("Take a message", replies[0])

	def test_a_failing_tool_tells_the_model_instead_of_going_silent(self):
		state = self.make_state()
		with patch.dict(ai_call_session.TOOLS, {"take_message": lambda *args: 1 / 0}):
			replies = ai_call_session.handle_event(
				state, make_response(("take_message", {"need": "x"})), SETTINGS
			)
		self.assertIn("call back", replies[0])


class TestCallRecord(FrappeTestCase):
	def setUp(self):
		if not is_erpnext_installed():
			self.skipTest("Call Log needs ERPNext")
		save_settings(enabled=1, monthly_spending_cap=20, answer_after_hours=1, handoff_number="900")
		frappe.get_single("AI Receptionist Settings").db_set("openai_api_key", "sk-test")

	def tearDown(self):
		frappe.db.rollback()

	def answer(self, call_id, route="after-hours"):
		with patch.object(openai_realtime, "post") as post, patch.object(frappe, "enqueue") as enqueue:
			result = ai_receptionist.get_event_result(make_event(call_id, route))
		return result, post, enqueue

	def test_an_answered_call_is_accepted_and_the_session_starts(self):
		result, post, enqueue = self.answer("rtc_accept")
		self.assertEqual(result["action"], "accept")
		self.assertTrue(result["sent_to_openai"])
		self.assertEqual(post.call_args.args[0], "calls/rtc_accept/accept")
		self.assertFalse(enqueue.call_args.kwargs["can_transfer"])

	def test_a_rejected_call_is_sent_back_to_the_pbx(self):
		frappe.db.set_single_value("AI Receptionist Settings", "enabled", 0)
		_result, post, enqueue = self.answer("rtc_reject")
		self.assertEqual(post.call_args.args[0], "calls/rtc_reject/reject")
		enqueue.assert_not_called()

	def test_the_end_of_the_call_saves_transcript_cost_and_summary(self):
		self.answer("rtc_save")
		state = ai_call_session.get_new_state("rtc_save", "ai-rtc_save", "overflow", True)
		state.update(lines=["Caller: hi", "Thandi: hello"], cost=0.1234, summary="Wants a quote")
		ai_call_session.save_call(state)
		call = frappe.get_doc("Call Log", "ai-rtc_save")
		self.assertEqual(call.custom_transcript, "Caller: hi\nThandi: hello")
		self.assertEqual(call.custom_ai_cost, 0.1234)
		self.assertEqual(call.summary, "Wants a quote")
		self.assertEqual(call.status, "Completed")

	def test_a_message_makes_a_todo_for_the_call_owner(self):
		self.answer("rtc_message")
		state = ai_call_session.get_new_state("rtc_message", "ai-rtc_message", "overflow", True)
		ai_call_session.TOOLS["take_message"](
			state, {"need": "Quote for a lawn", "caller_name": "Sipho", "summary": "Wants a quote"}, SETTINGS
		)
		todo = frappe.get_last_doc("ToDo", {"reference_name": "ai-rtc_message"})
		self.assertIn("Quote for a lawn", todo.description)
		self.assertEqual(state["summary"], "Wants a quote")
