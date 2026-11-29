import unittest
from unittest.mock import patch

import frappe
from frappe.model.document import Document
from frappe.tests.utils import FrappeTestCase

from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent
from freepbx.services.apps import is_crm_installed, is_erpnext_installed
from freepbx.services.call_history import app_write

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
		with app_write():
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


def make_crm_call_log(number=LEAD_NUMBER, direction="Outgoing", **values):
	outgoing = direction == "Outgoing"
	return frappe.get_doc(
		{
			"doctype": "CRM Call Log",
			"type": direction,
			"from": "+27115550100" if outgoing else number,
			"to": number if outgoing else "+27115550100",
			"status": "Initiated" if outgoing else "Ringing",
			"caller": USER if outgoing else None,
			"receiver": None if outgoing else USER,
			**values,
		}
	).insert(ignore_permissions=True)


class TestCopyToERPNext(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not (is_erpnext_installed() and is_crm_installed()):
			raise unittest.SkipTest("The mirror needs ERPNext and CRM")
		frappe.db.set_single_value("FreePBX Settings", "match_digits", 9)
		make_agent(USER, EXTENSION)
		cls.customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "Mirror Customer",
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
				"territory": frappe.db.get_value("Territory", {"is_group": 0}),
				"mobile_no": "+27 82 555 9872",
			}
		).insert(ignore_permissions=True)

	def test_manual_crm_call_writes_call_log(self):
		crm_call = make_crm_call_log("0825559872", duration=30)
		call = frappe.get_doc("Call Log", crm_call.name)
		self.assertEqual(
			(call.id, call.status, call.type, call.employee_user_id, call.duration),
			(crm_call.id, "Queued", "Outgoing", USER, 30),
		)
		links = {(link.link_doctype, link.link_name) for link in call.links}
		self.assertIn(("Customer", self.customer.name), links)

	def test_incoming_crm_call_takes_the_receiver(self):
		crm_call = make_crm_call_log(direction="Incoming")
		self.assertEqual(frappe.db.get_value("Call Log", crm_call.name, "employee_user_id"), USER)

	def test_one_save_on_each_side(self):
		crm_call = make_crm_call_log()
		call = frappe.get_doc("Call Log", crm_call.name)
		call.status = "Completed"
		with app_write(), patch.object(Document, "save", autospec=True, side_effect=Document.save) as save:
			call.save(ignore_permissions=True)
		saved = sorted(args[0].doctype for args, _kwargs in save.call_args_list)
		self.assertEqual(saved, ["CRM Call Log", "Call Log"])
		self.assertEqual(frappe.db.get_value("CRM Call Log", crm_call.name, "status"), "Completed")

	def test_crm_note_becomes_the_summary(self):
		note = frappe.get_doc(
			{"doctype": "FCRM Note", "title": "Call note", "content": "<p>Gate code &amp; dogs</p>"}
		).insert(ignore_permissions=True)
		crm_call = make_crm_call_log(note=note.name)
		self.assertEqual(frappe.db.get_value("Call Log", crm_call.name, "summary"), "Gate code & dogs")

		note.content = "<p>Gate code changed</p>"
		note.save(ignore_permissions=True)
		self.assertEqual(frappe.db.get_value("Call Log", crm_call.name, "summary"), "Gate code changed")

	def test_deal_links_its_customer(self):
		deal = frappe.db.get_value("CRM Deal", {}, "name")
		if not deal:
			self.skipTest("No CRM Deal on the site")
		with patch("freepbx.services.mirror.get_deal_customer", return_value=self.customer.name) as lookup:
			crm_call = make_crm_call_log("0115550000", reference_doctype="CRM Deal", reference_docname=deal)
		lookup.assert_called_once_with(deal)
		links = {
			(link.link_doctype, link.link_name) for link in frappe.get_doc("Call Log", crm_call.name).links
		}
		self.assertEqual(links, {("Customer", self.customer.name)})

	def test_deal_customer_needs_the_erpnext_sync(self):
		from freepbx.services.mirror import get_deal_customer

		self.assertIsNone(get_deal_customer("CRM-DEAL-ANY"))

	def test_nothing_is_written_without_erpnext(self):
		with patch("freepbx.services.mirror.is_erpnext_installed", return_value=False):
			crm_call = make_crm_call_log()
		self.assertFalse(frappe.db.exists("Call Log", crm_call.name))
