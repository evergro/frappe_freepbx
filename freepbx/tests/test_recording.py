import re
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.api import recording as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user
from freepbx.services import calls_tab
from freepbx.services.apps import is_crm_installed, is_erpnext_installed
from freepbx.services.call_log import get_call_doctype
from freepbx.services.recording import get_recording_path, get_recording_url, get_saved_path
from freepbx.tests.test_cdr_sync import incoming_row

LISTENER = "recording-owner@freepbx.test"
STRANGER = "recording-stranger@freepbx.test"
MANAGER = "recording-manager@freepbx.test"
RECORDING_FILE = "external-9361-0825550177-20261129-100000-1795986198.205.wav"
AUDIO = bytes(range(256)) * 40


class FakeUpstream:
	"""Answers like the PBX's Apache: the whole file, or 206 with the asked bytes."""

	def __init__(self, range_header: str | None):
		self.status_code, self.body = 200, AUDIO
		self.headers = {"Content-Type": "audio/x-wav", "Accept-Ranges": "bytes"}
		if range_header:
			start, end = map(int, re.match(r"bytes=(\d+)-(\d+)", range_header).groups())
			self.status_code, self.body = 206, AUDIO[start : end + 1]
			self.headers["Content-Range"] = f"bytes {start}-{end}/{len(AUDIO)}"
		self.headers["Content-Length"] = str(len(self.body))

	def iter_content(self, chunk_size):
		yield self.body

	def close(self):
		pass


def fake_get(url, headers, **kwargs):
	return FakeUpstream(headers.get("Range"))


class TestRecording(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_agent(LISTENER, "9361")
		make_user(STRANGER)
		frappe.get_doc("User", make_user(MANAGER)).add_roles("FreePBX Manager")
		settings = frappe.get_single("FreePBX Settings")
		settings.update({"recording_base_url": "http://pbx.test:8090/", "recording_user": "frappe"})
		settings.flags.ignore_mandatory = True
		settings.save()
		cls.call_id = cls.make_recorded_call()

	@classmethod
	def make_recorded_call(cls) -> str:
		from freepbx.services.cdr.sync import CallHistorySync

		linkedid = frappe.generate_hash(length=10)
		row = incoming_row(linkedid, "9361", recordingfile=RECORDING_FILE)
		settings = frappe.get_single("FreePBX Settings")
		settings.update({"cdr_time_zone": "UTC", "last_cdr_sync": None, "fallback_user": "Administrator"})
		with patch("freepbx.services.cdr.sync.fetch_rows", return_value=[row]):
			CallHistorySync(settings).run()
		return f"cdr-{linkedid}-9361"

	def tearDown(self):
		frappe.set_user("Administrator")

	def play(self, user: str, range_header: str | None = None, method=None):
		frappe.set_user(user)
		with (
			patch("freepbx.services.recording.requests.get", side_effect=fake_get) as upstream,
			patch("frappe.get_request_header", return_value=range_header),
		):
			response = (method or api.get_recording)(self.call_id)
		self.upstream_url = upstream.call_args.args[0]
		return response

	def test_path_comes_from_the_recording_file_name(self):
		self.assertEqual(get_recording_path(RECORDING_FILE), f"2026/11/29/{RECORDING_FILE}")
		self.assertIsNone(get_recording_path("../../etc/passwd"))
		self.assertIsNone(get_recording_path("x-20261129-100000-1.wav/../../a.wav"))

	def test_saved_url_names_the_file_and_refuses_other_paths(self):
		url = get_recording_url("call-1", RECORDING_FILE)
		self.assertEqual(get_saved_path(url), f"2026/11/29/{RECORDING_FILE}")
		tampered = url.replace("2026%2F11%2F29", "..%2F..%2Fetc")
		self.assertNotEqual(tampered, url)
		with self.assertRaises(frappe.ValidationError):
			get_saved_path(tampered)

	def test_answered_cdr_call_stores_its_recording_url(self):
		url = frappe.db.get_value(get_call_doctype(), self.call_id, "recording_url")
		self.assertEqual(url, get_recording_url(self.call_id, RECORDING_FILE))

	def test_same_recording_url_on_call_log_and_crm_call_log(self):
		if not (is_erpnext_installed() and is_crm_installed()):
			self.skipTest("Needs ERPNext and CRM")
		erpnext_url = frappe.db.get_value("Call Log", self.call_id, "recording_url")
		self.assertEqual(frappe.db.get_value("CRM Call Log", self.call_id, "recording_url"), erpnext_url)

	def test_user_on_the_call_gets_the_audio_from_the_saved_path(self):
		response = self.play(LISTENER)
		self.assertEqual((response.status_code, b"".join(response.response)), (200, AUDIO))
		self.assertEqual(self.upstream_url, f"http://pbx.test:8090/2026/11/29/{RECORDING_FILE}")
		self.assertEqual(response.headers["Cache-Control"], "private, no-store")

	def test_manager_gets_the_audio(self):
		self.assertEqual(self.play(MANAGER).status_code, 200)

	def test_range_answers_206_with_100_bytes(self):
		response = self.play(MANAGER, "bytes=0-99")
		self.assertEqual(response.status_code, 206)
		self.assertEqual(len(b"".join(response.response)), 100)
		self.assertEqual(response.headers["Content-Range"], f"bytes 0-99/{len(AUDIO)}")

	def test_user_not_on_the_call_is_refused(self):
		with self.assertRaises(frappe.PermissionError):
			self.play(STRANGER)

	def test_crm_proxy_refuses_user_not_on_the_call(self):
		if not is_crm_installed():
			self.skipTest("CRM is not installed")
		from freepbx.overrides import get_recording_url as crm_override

		with self.assertRaises(frappe.PermissionError):
			self.play(STRANGER, method=crm_override)
		self.assertEqual(self.play(LISTENER, method=crm_override).status_code, 200)

	def test_twilio_call_goes_to_crms_own_proxy(self):
		if not is_crm_installed():
			self.skipTest("CRM is not installed")
		from freepbx.overrides import get_recording_url as crm_override

		twilio = frappe.get_doc(
			{
				"doctype": "CRM Call Log",
				"id": "twilio-" + frappe.generate_hash(length=8),
				"type": "Incoming",
				"status": "Completed",
				"telephony_medium": "Twilio",
				"from": "0825550177",
				"to": "0115550100",
				"recording_url": "https://api.twilio.com/recording.wav",
			}
		).insert(ignore_permissions=True)
		with patch("crm.integrations.api.get_recording_url", return_value="crm-default") as crm_default:
			self.assertEqual(crm_override(twilio.name), "crm-default")
		crm_default.assert_called_once_with(twilio.name)

	def test_calls_tab_hides_the_recording_from_users_not_on_the_call(self):
		def recording_for(user):
			frappe.set_user(user)
			rows = [frappe._dict(employee_user_id=LISTENER, recording_url="/api/method/…")]
			calls_tab.hide_recordings(rows)
			return rows[0].recording_url

		self.assertTrue(recording_for(LISTENER))
		self.assertTrue(recording_for(MANAGER))
		self.assertIsNone(recording_for(STRANGER))
