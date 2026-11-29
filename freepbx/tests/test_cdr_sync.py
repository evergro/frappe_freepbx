from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import get_system_timezone, now_datetime

from freepbx.api import call_log as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent, make_user
from freepbx.services.call_log import get_call_doctype
from freepbx.services.cdr.sync import CallHistorySync

OWNER = "cdr-owner@freepbx.test"
OTHER = "cdr-other@freepbx.test"
FALLBACK = "cdr-fallback@freepbx.test"
TRUNK = "PJSIP/0875500399-0000004e"
CUSTOMER = "0825550177"
# 10:00 UTC on the PBX is 12:00 in Johannesburg, the site's time zone
CALL_START = datetime(2026, 11, 29, 10, 0, 0)


def make_row(linkedid: str, **values) -> dict:
	row = {
		"calldate": CALL_START,
		"src": "",
		"dst": "",
		"dcontext": "from-internal",
		"channel": "",
		"dstchannel": "",
		"lastapp": "Dial",
		"duration": 30,
		"billsec": 20,
		"disposition": "ANSWERED",
		"linkedid": linkedid,
		"recordingfile": "",
		"cnum": "",
		"sequence": 1,
	}
	return {**row, **values}


def outgoing_row(linkedid: str, **values) -> dict:
	"""A desk phone call out: `src` is the trunk's caller ID, the extension is in `cnum`."""
	desk_phone = {
		"src": "0875500399",
		"cnum": "9341",
		"dst": CUSTOMER,
		"channel": "PJSIP/9341-000000c6",
		"dstchannel": "PJSIP/0875500399-000000c7",
	}
	return make_row(linkedid, **{**desk_phone, **values})


def incoming_row(linkedid: str, extension: str = "9341", **values) -> dict:
	from_trunk = {
		"src": CUSTOMER,
		"cnum": CUSTOMER,
		"dst": extension,
		"dcontext": "ext-local",
		"channel": TRUNK,
		"dstchannel": f"PJSIP/{extension}-0000004f",
	}
	return make_row(linkedid, **{**from_trunk, **values})


class TestCDRSync(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_agent(OWNER, "9341")
		make_agent(OTHER, "9342")
		make_user(FALLBACK)
		cls.doctype = get_call_doctype()

	def setUp(self):
		self.settings = frappe.get_single("FreePBX Settings")
		self.settings.update({"fallback_user": FALLBACK, "cdr_time_zone": "UTC", "last_cdr_sync": None})

	def sync(self, rows: list[dict]) -> bool:
		with patch("freepbx.services.cdr.sync.fetch_rows", return_value=rows) as fetch:
			self.fetch = fetch
			return CallHistorySync(self.settings).run()

	def get_call(self, linkedid: str, extension: str = "9341"):
		return frappe.get_doc(self.doctype, f"cdr-{linkedid}-{extension}")

	def get_owner(self, call) -> str:
		if call.doctype == "Call Log":
			return call.employee_user_id
		return call.caller if call.type == "Outgoing" else call.receiver

	def test_outgoing_desk_phone_call(self):
		linkedid = frappe.generate_hash(length=10)
		self.assertTrue(self.sync([outgoing_row(linkedid)]))
		call = self.get_call(linkedid)
		self.assertEqual((call.type, call.status, call.duration), ("Outgoing", "Completed", 20))
		self.assertEqual((call.get("from"), call.to, call.medium), ("9341", CUSTOMER, "9341"))
		self.assertEqual(self.get_owner(call), OWNER)
		self.assertEqual(call.start_time, datetime(2026, 11, 29, 12, 0, 0))
		self.assertEqual(call.end_time, datetime(2026, 11, 29, 12, 0, 30))

	def test_ring_group_answered_by_one_extension(self):
		linkedid = frappe.generate_hash(length=10)
		ring_group = {"dst": "600", "dcontext": "ext-group"}
		self.sync(
			[
				incoming_row(linkedid, "9341", **ring_group),
				incoming_row(linkedid, "9342", disposition="NO ANSWER", billsec=0, **ring_group),
			]
		)
		answered, missed = self.get_call(linkedid, "9341"), self.get_call(linkedid, "9342")
		self.assertEqual(
			(answered.type, answered.status, self.get_owner(answered)), ("Incoming", "Completed", OWNER)
		)
		self.assertEqual((missed.status, self.get_owner(missed)), ("No Answer", OTHER))
		self.assertEqual(answered.get("from"), CUSTOMER)

	def test_call_that_goes_to_voicemail_is_missed(self):
		linkedid = frappe.generate_hash(length=10)
		voicemail = incoming_row(linkedid, lastapp="VoiceMail", dstchannel="", billsec=8, sequence=2)
		self.sync([incoming_row(linkedid, disposition="NO ANSWER", billsec=0), voicemail])
		call = self.get_call(linkedid)
		self.assertEqual((call.status, call.duration), ("No Answer", 0))

	def test_same_rows_read_twice_give_one_call(self):
		linkedid = frappe.generate_hash(length=10)
		rows = [outgoing_row(linkedid), incoming_row(linkedid, "9342")]
		self.sync(rows)
		self.sync(rows)
		names = frappe.get_all(self.doctype, filters={"id": ("like", f"cdr-{linkedid}-%")}, pluck="name")
		self.assertEqual(len(names), 2)

	def test_extension_without_agent_goes_to_fallback_user(self):
		linkedid = frappe.generate_hash(length=10)
		self.sync([incoming_row(linkedid, "9349")])
		self.assertEqual(self.get_owner(self.get_call(linkedid, "9349")), FALLBACK)

	def test_feature_codes_and_internal_calls_are_not_logged(self):
		linkedid = frappe.generate_hash(length=10)
		self.sync(
			[
				make_row(
					linkedid, src="9341", cnum="9341", dst="*78", channel="PJSIP/9341-1", lastapp="Hangup"
				),
				make_row(
					linkedid,
					src="9342",
					cnum="9342",
					dst="9341",
					channel="PJSIP/9342-2",
					dstchannel="PJSIP/9341-3",
				),
			]
		)
		self.assertFalse(frappe.get_all(self.doctype, filters={"id": ("like", f"cdr-{linkedid}-%")}))

	def test_withheld_caller_is_logged(self):
		linkedid = frappe.generate_hash(length=10)
		self.sync([incoming_row(linkedid, src="", cnum="")])
		expected = "Anonymous" if self.doctype == "Call Log" else "0"
		self.assertEqual(self.get_call(linkedid).get("from"), expected)

	def test_reads_from_last_sync_less_ten_minutes_in_pbx_time(self):
		self.settings.last_cdr_sync = datetime(2026, 11, 29, 12, 30, 0)
		self.sync([])
		self.assertEqual(self.fetch.call_args.args[1], datetime(2026, 11, 29, 10, 20, 0))
		self.assertIsNotNone(frappe.db.get_single_value("FreePBX Settings", "last_cdr_sync"))

	def test_failed_call_stops_without_moving_last_sync(self):
		before = datetime(2026, 11, 29, 9, 0, 0)
		frappe.db.set_single_value("FreePBX Settings", "last_cdr_sync", before)
		self.settings.last_cdr_sync = before
		linkedid = frappe.generate_hash(length=10)
		with patch.object(CallHistorySync, "write_call", side_effect=ValueError("broken row")):
			self.assertFalse(self.sync([outgoing_row(linkedid)]))
		self.assertEqual(frappe.db.get_single_value("FreePBX Settings", "last_cdr_sync"), before)
		self.assertTrue(frappe.db.exists("Error Log", {"method": ("like", f"%{linkedid}%")}))


BROWSER_USER = "cdr-browser@freepbx.test"


class TestBrowserCallMerge(FrappeTestCase):
	"""A call made in the browser and found again in the CDR is stored once (decision 5)."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_agent(BROWSER_USER, "9351")
		cls.doctype = get_call_doctype()

	def setUp(self):
		self.settings = frappe.get_single("FreePBX Settings")
		self.settings.update(
			{"fallback_user": "Administrator", "cdr_time_zone": "UTC", "last_cdr_sync": None}
		)

	def tearDown(self):
		frappe.set_user("Administrator")

	def start_browser_call(self, number: str, direction: str = "Outgoing") -> str:
		frappe.set_user(BROWSER_USER)
		name = api.start_call(number, direction)["name"]
		frappe.set_user("Administrator")
		return name

	def pbx_time(self, seconds_from_now: int) -> datetime:
		"""Now plus some seconds, in the PBX's time zone (UTC), the way the CDR writes it."""
		moment = now_datetime() + timedelta(seconds=seconds_from_now)
		return CallHistorySync.convert(moment, ZoneInfo(get_system_timezone()), ZoneInfo("UTC"))

	def sync(self, rows: list[dict]):
		with patch("freepbx.services.cdr.sync.fetch_rows", return_value=rows):
			self.assertTrue(CallHistorySync(self.settings).run())

	def desk_row(self, linkedid: str, seconds_from_now: int, **values) -> dict:
		browser = {
			"cnum": "9351",
			"channel": "PJSIP/9351-00000001",
			"calldate": self.pbx_time(seconds_from_now),
		}
		return outgoing_row(linkedid, **{**browser, **values})

	def count_cdr_calls(self, linkedid: str) -> int:
		return frappe.db.count(self.doctype, {"id": ("like", f"cdr-{linkedid}-%")})

	def test_cdr_row_20_seconds_later_fills_the_browser_call(self):
		name = self.start_browser_call("+27 82 555 0177")
		linkedid = frappe.generate_hash(length=10)
		self.sync([self.desk_row(linkedid, 20, billsec=42)])
		call = frappe.get_doc(self.doctype, name)
		self.assertEqual((call.status, call.duration), ("Completed", 42))
		self.assertEqual(self.count_cdr_calls(linkedid), 0)

	def test_incoming_browser_call_is_matched_on_the_caller(self):
		name = self.start_browser_call(CUSTOMER, "Incoming")
		linkedid = frappe.generate_hash(length=10)
		self.sync([incoming_row(linkedid, "9351", calldate=self.pbx_time(-5), billsec=15)])
		self.assertEqual(frappe.db.get_value(self.doctype, name, "duration"), 15)
		self.assertEqual(self.count_cdr_calls(linkedid), 0)

	def test_row_outside_the_window_is_a_new_call(self):
		name = self.start_browser_call(CUSTOMER)
		linkedid = frappe.generate_hash(length=10)
		self.sync([self.desk_row(linkedid, 90)])
		self.assertEqual(self.count_cdr_calls(linkedid), 1)
		self.assertNotEqual(frappe.db.get_value(self.doctype, name, "status"), "Completed")

	def test_read_twice_still_one_record(self):
		name = self.start_browser_call(CUSTOMER)
		linkedid = frappe.generate_hash(length=10)
		rows = [self.desk_row(linkedid, 10, billsec=7)]
		self.sync(rows)
		self.sync(rows)
		self.assertEqual(frappe.db.get_value(self.doctype, name, "duration"), 7)
		self.assertEqual(self.count_cdr_calls(linkedid), 0)

	def test_quick_redial_gives_each_call_its_own_cdr_row(self):
		first, second = self.start_browser_call(CUSTOMER), self.start_browser_call(CUSTOMER)
		self.sync(
			[
				self.desk_row(frappe.generate_hash(length=10), 1, billsec=11),
				self.desk_row(frappe.generate_hash(length=10), 30, billsec=22),
			]
		)
		durations = {frappe.db.get_value(self.doctype, name, "duration") for name in (first, second)}
		self.assertEqual(durations, {11, 22})

	def test_call_copied_from_the_crm_fork_is_matched_on_its_start_time(self):
		"""Copied on a later day, so `creation` is far from the call. Its id is a plain hash."""
		started = datetime(2026, 11, 3, 10, 58, 49)
		call = frappe.get_doc(
			{
				"doctype": self.doctype,
				"id": frappe.generate_hash(length=12),
				"type": "Outgoing",
				"status": "Completed",
				"medium": "9351",
				"from": "9351",
				"to": CUSTOMER,
				"start_time": started,
				**({"employee_user_id": BROWSER_USER} if self.doctype == "Call Log" else {}),
			}
		).insert(ignore_permissions=True)
		linkedid = frappe.generate_hash(length=10)
		pbx_start = CallHistorySync.convert(started, ZoneInfo(get_system_timezone()), ZoneInfo("UTC"))
		self.sync([self.desk_row(linkedid, 0, calldate=pbx_start + timedelta(seconds=5), billsec=33)])
		self.assertEqual(frappe.db.get_value(self.doctype, call.name, "duration"), 33)
		self.assertEqual(self.count_cdr_calls(linkedid), 0)


class TestCDRClassification(FrappeTestCase):
	"""Spec 010 Phase 3: an outside call from a number nobody has asks its user, or the fallback user."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not frappe.db.exists("FreePBX Telephony Agent", OWNER):
			make_agent(OWNER, "9341")
		make_user(FALLBACK)

	def setUp(self):
		self.settings = frappe.get_single("FreePBX Settings")
		self.settings.update({"fallback_user": FALLBACK, "cdr_time_zone": "UTC", "last_cdr_sync": None})

	def sync(self, rows):
		with patch("freepbx.services.cdr.sync.fetch_rows", return_value=rows):
			self.assertTrue(CallHistorySync(self.settings).run())

	def unknown(self) -> str:
		return "08" + frappe.generate_hash(length=8).translate(str.maketrans("abcdef", "123456"))

	def test_extension_without_agent_asks_the_fallback_user(self):
		number = self.unknown()
		self.sync([incoming_row(frappe.generate_hash(length=10), "9349", src=number, cnum=number)])
		key = number[-9:]
		self.assertEqual(frappe.db.get_value("FreePBX Call Classification", key, "user"), FALLBACK)
		todo = frappe.db.get_value("ToDo", {"reference_name": key}, ["allocated_to", "status"], as_dict=True)
		self.assertEqual((todo.allocated_to, todo.status), (FALLBACK, "Open"))

	def test_desk_phone_call_asks_the_extensions_user(self):
		number = self.unknown()
		self.sync([outgoing_row(frappe.generate_hash(length=10), dst=number)])
		self.assertEqual(frappe.db.get_value("FreePBX Call Classification", number[-9:], "user"), OWNER)

	def test_reading_the_call_again_does_not_ask_twice(self):
		number = self.unknown()
		rows = [outgoing_row(frappe.generate_hash(length=10), dst=number)]
		self.sync(rows)
		self.sync(rows)
		self.assertEqual(frappe.db.count("ToDo", {"reference_name": number[-9:]}), 1)

	def test_withheld_caller_is_logged_but_not_asked(self):
		linkedid = frappe.generate_hash(length=10)
		self.sync([incoming_row(linkedid, src="", cnum="")])
		self.assertTrue(frappe.db.exists(get_call_doctype(), f"cdr-{linkedid}-9341"))
		self.assertFalse(frappe.db.exists("FreePBX Call Classification", {"display_number": "Anonymous"}))
