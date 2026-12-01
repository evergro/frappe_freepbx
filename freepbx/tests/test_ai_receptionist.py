import base64
import hashlib
import hmac
import json
import time
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_months, now_datetime

from freepbx.api import ai_receptionist as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_user
from freepbx.services import ai_receptionist
from freepbx.services.ai_receptionist import (
	get_answer_decision,
	get_sip_number,
	get_spent_this_month,
	handle_event,
	is_signature_valid,
)
from freepbx.services.apps import is_erpnext_installed

SECRET = "whsec_" + base64.b64encode(b"evergro-test-secret-32-bytes-long").decode()
BODY = b'{"type": "realtime.call.incoming"}'
STAFF = "ai-staff@freepbx.test"


def sign(webhook_id: str, timestamp: str, body: bytes, secret: str = SECRET) -> str:
	key = base64.b64decode(secret.removeprefix("whsec_"))
	digest = hmac.new(key, f"{webhook_id}.{timestamp}.".encode() + body, hashlib.sha256).digest()
	return "v1," + base64.b64encode(digest).decode()


def save_settings(**values):
	settings = frappe.get_single("AI Receptionist Settings")
	settings.update(
		{
			"assistant_name": "Thandi",
			"greeting": "Hi, I'm Thandi, an AI assistant. This call is recorded.",
			"instructions": "Take a message.",
			"model": "gpt-realtime-2.1-mini",
			"voice": "marin",
			"webhook_secret": SECRET,
			**values,
		}
	)
	return settings.save()


def make_event(call_id: str, route: str = "after-hours", caller: str = "+27715550199") -> dict:
	return {
		"type": "realtime.call.incoming",
		"data": {
			"call_id": call_id,
			"sip_headers": [
				{"name": "From", "value": f'"Caller" <sip:{caller}@pbx.example>;tag=1'},
				{"name": "To", "value": "<sip:proj_test@sip.api.openai.com>"},
				{"name": "X-Evergro-Route", "value": route},
			],
		},
	}


class TestSignature(FrappeTestCase):
	def test_a_good_signature_passes_and_any_change_fails(self):
		now = str(int(time.time()))
		good = sign("msg_1", now, BODY)
		self.assertTrue(is_signature_valid(SECRET, "msg_1", now, good, BODY))
		self.assertTrue(is_signature_valid(SECRET, "msg_1", now, "v1,bm90LWl0 " + good, BODY))
		other = "whsec_" + base64.b64encode(b"another-secret").decode()
		self.assertFalse(is_signature_valid(other, "msg_1", now, good, BODY))
		self.assertFalse(is_signature_valid(SECRET, "msg_1", now, good, BODY + b" "))
		self.assertFalse(is_signature_valid(SECRET, "msg_2", now, good, BODY))
		self.assertFalse(is_signature_valid(SECRET, "msg_1", now, "", BODY))
		self.assertFalse(is_signature_valid("", "msg_1", now, good, BODY))
		self.assertFalse(is_signature_valid("whsec_not base64!", "msg_1", now, good, BODY))

	def test_an_old_or_future_timestamp_fails(self):
		old = str(int(time.time()) - 6 * 60)
		self.assertFalse(is_signature_valid(SECRET, "msg_1", old, sign("msg_1", old, BODY), BODY))
		future = str(int(time.time()) + 6 * 60)
		self.assertFalse(is_signature_valid(SECRET, "msg_1", future, sign("msg_1", future, BODY), BODY))

	def test_the_number_is_read_from_a_sip_header(self):
		self.assertEqual(get_sip_number('"Jo" <sip:+27825550142@pbx>;tag=x'), "+27825550142")
		self.assertEqual(get_sip_number("<sips:0825550142@pbx>"), "0825550142")
		self.assertEqual(get_sip_number("anonymous"), "")


class TestSettings(FrappeTestCase):
	def test_the_greeting_must_say_ai_and_recorded(self):
		self.assertRaisesRegex(
			frappe.ValidationError, "AI, recorded", save_settings, greeting="Hello, this is Evergro."
		)
		settings = save_settings(openai_project_id=" proj_abc ")
		self.assertEqual(settings.sip_uri, "sip:proj_abc@sip.api.openai.com;transport=tls")
		self.assertTrue(
			settings.webhook_url.endswith("/api/method/freepbx.api.ai_receptionist.receive_event")
		)

	def test_only_managers_read_the_settings(self):
		make_user(STAFF)
		self.assertFalse(frappe.has_permission("AI Receptionist Settings", "read", user=STAFF))
		self.assertTrue(frappe.has_permission("AI Receptionist Settings", "read", user="Administrator"))


class TestAnswerDecision(FrappeTestCase):
	def setUp(self):
		if not is_erpnext_installed():
			self.skipTest("ERPNext is not installed")
		self.settings = save_settings(
			enabled=1,
			answer_after_hours=1,
			answer_overflow=0,
			answer_every_call=0,
			monthly_spending_cap=20,
			openai_api_key="sk-test-not-real",
		)
		# no test reaches OpenAI: every request goes through `openai_realtime.post`
		self.post = self.start_patch("freepbx.services.openai_realtime.post")
		self.enqueue = self.start_patch("frappe.enqueue")

	def start_patch(self, target: str):
		patcher = patch(target)
		self.addCleanup(patcher.stop)
		return patcher.start()

	def test_each_reason_to_reject_and_the_one_to_answer(self):
		self.assertEqual(get_answer_decision(self.settings, "after-hours"), (True, "answer"))
		self.assertEqual(
			get_answer_decision(self.settings, "overflow"), (False, "route overflow is not ticked")
		)
		self.assertEqual(get_answer_decision(self.settings, ""), (False, "route none is not ticked"))
		self.settings.answer_every_call = 1
		self.assertEqual(get_answer_decision(self.settings, "")[0], True)
		self.settings.monthly_spending_cap = 0
		self.assertEqual(get_answer_decision(self.settings, "after-hours"), (False, "spending cap reached"))
		self.settings.enabled = 0
		self.assertEqual(get_answer_decision(self.settings, "after-hours"), (False, "switched off"))

	def test_no_api_key_answers_nothing(self):
		self.settings.openai_api_key = ""
		self.settings.save()
		self.assertEqual(get_answer_decision(self.settings, "after-hours"), (False, "no API key"))

	def test_spent_this_month_counts_only_this_months_ai_calls(self):
		before = get_spent_this_month()
		handle_event("msg_spent_1", make_event("rtc_spent_1"))
		frappe.db.set_value("Call Log", "ai-rtc_spent_1", "custom_ai_cost", 12.5)
		handle_event("msg_spent_2", make_event("rtc_spent_2"))
		frappe.db.set_value(
			"Call Log",
			"ai-rtc_spent_2",
			{"custom_ai_cost": 99, "start_time": add_months(now_datetime(), -2)},
		)
		self.assertAlmostEqual(get_spent_this_month() - before, 12.5)
		self.settings.monthly_spending_cap = before + 12.5
		self.assertEqual(get_answer_decision(self.settings, "after-hours"), (False, "spending cap reached"))

	def test_an_event_makes_one_call_log_and_one_log_entry(self):
		result = handle_event("msg_once", make_event("rtc_once"))
		self.assertEqual(
			result,
			{
				"action": "accept",
				"reason": "answer",
				"call_id": "rtc_once",
				"call_log": "ai-rtc_once",
				"sent_to_openai": True,
			},
		)
		call = frappe.get_doc("Call Log", "ai-rtc_once")
		self.assertEqual(
			(call.type, call.status, call.medium, call.get("from")),
			("Incoming", "Ringing", "AI receptionist", "+27715550199"),
		)
		self.assertEqual(handle_event("msg_once", make_event("rtc_once")), {"action": "duplicate"})
		handle_event("msg_again", make_event("rtc_once"))
		self.assertEqual(frappe.db.count("Call Log", {"id": "ai-rtc_once"}), 1)
		logs = frappe.get_all(
			"Integration Request",
			{"integration_request_service": "OpenAI Realtime", "request_id": "msg_once"},
			["reference_docname", "output"],
		)
		self.assertEqual(len(logs), 1)
		self.assertEqual(logs[0].reference_docname, "ai-rtc_once")

	def test_a_rejected_call_is_logged_without_a_call_log(self):
		result = handle_event("msg_rejected", make_event("rtc_rejected", route="overflow"))
		self.assertEqual((result["action"], result["call_log"]), ("reject", None))
		self.assertFalse(frappe.db.exists("Call Log", "ai-rtc_rejected"))
		self.assertTrue(frappe.db.exists("Integration Request", {"request_id": "msg_rejected"}))

	def test_other_events_are_logged_and_ignored(self):
		self.assertEqual(handle_event("msg_other", {"type": "response.completed"}), {"action": "ignored"})

	def test_the_decision_is_sent_to_openai_once(self):
		handle_event("msg_sent", make_event("rtc_sent"))
		self.post.assert_called_once()
		self.assertEqual(self.post.call_args.args[0], "calls/rtc_sent/accept")

	def test_a_repeated_delivery_sends_nothing_more(self):
		handle_event("msg_repeat", make_event("rtc_repeat"))
		handle_event("msg_repeat", make_event("rtc_repeat"))
		self.post.assert_called_once()


class TestWebhook(FrappeTestCase):
	def setUp(self):
		save_settings()

	def call(self, headers: dict, body: bytes):
		previous = getattr(frappe.local, "request", None)
		frappe.local.request = frappe._dict(headers=headers, get_data=lambda: body)
		try:
			return api.receive_event()
		finally:
			frappe.local.request = previous

	def test_a_bad_or_missing_signature_is_refused(self):
		now = str(int(time.time()))
		body = json.dumps({"type": "response.completed"}).encode()
		bad = {
			"webhook-id": "msg_bad",
			"webhook-timestamp": now,
			"webhook-signature": sign("msg_bad", now, b"other"),
		}
		self.assertRaises(frappe.AuthenticationError, self.call, bad, body)
		self.assertRaises(frappe.AuthenticationError, self.call, {}, body)
		self.assertEqual(frappe.AuthenticationError.http_status_code, 401)

	def test_a_signed_event_is_handled(self):
		now = str(int(time.time()))
		body = json.dumps({"type": "response.completed"}).encode()
		headers = {
			"webhook-id": "msg_good",
			"webhook-timestamp": now,
			"webhook-signature": sign("msg_good", now, body),
		}
		self.assertEqual(self.call(headers, body), {"action": "ignored"})
		self.assertTrue(frappe.db.exists("Integration Request", {"request_id": "msg_good"}))

	def test_the_endpoint_is_guest_and_post_only(self):
		self.assertIn(api.receive_event, frappe.guest_methods)
		self.assertIn("POST", frappe.allowed_http_methods_for_whitelisted_func[api.receive_event])
		self.assertNotIn("GET", frappe.allowed_http_methods_for_whitelisted_func[api.receive_event])
		self.assertEqual(ai_receptionist.SERVICE, "OpenAI Realtime")
