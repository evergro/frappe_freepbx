import unittest
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent
from freepbx.services.apps import is_crm_installed, is_erpnext_installed

USER = "mirror-owner@freepbx.test"
EXTENSION = "9371"
LEAD_NUMBER = "0825559871"


def make_call_log(number=LEAD_NUMBER, direction="Outgoing", **values):
	outgoing = direction == "Outgoing"
	return frappe.get_doc(
		{
			"doctype": "Call Log",
			"id": "fpbx-" + frappe.generate_hash(length=12),
			"type": direction,
			"medium": EXTENSION,
			"from": EXTENSION if outgoing else number,
			"to": number if outgoing else EXTENSION,
			"status": "Queued" if outgoing else "Ringing",
			"employee_user_id": USER,
			**values,
		}
	).insert(ignore_permissions=True)


class TestCopyToCRM(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not (is_erpnext_installed() and is_crm_installed()):
			raise unittest.SkipTest("The mirror needs ERPNext and CRM")
		make_agent(USER, EXTENSION)
		cls.lead = frappe.get_doc(
			{"doctype": "CRM Lead", "first_name": "Mirror Lead", "mobile_no": LEAD_NUMBER}
		).insert(ignore_permissions=True)

	def test_insert_writes_crm_call_log_with_same_id(self):
		call = make_call_log()
		mirror = frappe.get_doc("CRM Call Log", call.name)
		self.assertEqual(
			(mirror.id, mirror.status, mirror.type, mirror.caller, mirror.telephony_medium),
			(call.id, "Initiated", "Outgoing", USER, "FreePBX"),
		)
		self.assertEqual((mirror.get("from"), mirror.to, mirror.medium), (EXTENSION, LEAD_NUMBER, EXTENSION))
		self.assertEqual((mirror.reference_doctype, mirror.reference_docname), ("CRM Lead", self.lead.name))

	def test_incoming_call_sets_receiver(self):
		call = make_call_log(direction="Incoming")
		mirror = frappe.get_doc("CRM Call Log", call.name)
		self.assertEqual((mirror.status, mirror.receiver, mirror.caller), ("Ringing", USER, None))

	def test_update_changes_the_mirror(self):
		call = make_call_log()
		call.update({"status": "Completed", "duration": 42})
		call.save(ignore_permissions=True)
		mirror = frappe.get_doc("CRM Call Log", call.name)
		self.assertEqual((mirror.status, mirror.duration), ("Completed", 42))

	def test_summary_becomes_an_fcrm_note_on_the_lead(self):
		call = make_call_log(summary="Wants a quote & a visit")
		note = frappe.get_doc("FCRM Note", frappe.db.get_value("CRM Call Log", call.name, "note"))
		self.assertEqual((note.reference_doctype, note.reference_docname), ("CRM Lead", self.lead.name))
		self.assertIn("Wants a quote", note.content)

		call.summary = "Quote sent"
		call.save(ignore_permissions=True)
		self.assertEqual(frappe.db.get_value("CRM Call Log", call.name, "note"), note.name)
		self.assertEqual(frappe.db.get_value("FCRM Note", note.name, "content"), "Quote sent")

	def test_withheld_number_is_cleaned_for_crm(self):
		call = make_call_log(number="anonymous", direction="Incoming")
		self.assertEqual(frappe.db.get_value("CRM Call Log", call.name, "from"), "0")
		self.assertEqual(call.get("from"), "anonymous")

	def test_call_from_another_medium_is_manual(self):
		call = make_call_log(medium="+27115550100")
		self.assertEqual(frappe.db.get_value("CRM Call Log", call.name, "telephony_medium"), "Manual")

	def test_nothing_is_written_without_crm(self):
		with patch("freepbx.services.mirror.is_crm_installed", return_value=False):
			call = make_call_log()
		self.assertFalse(frappe.db.exists("CRM Call Log", call.name))
