from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.api import call_log as api
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent
from freepbx.services.apps import is_crm_installed, is_erpnext_installed
from freepbx.services.numbers import get_match_key
from freepbx.services.parties import find_parties

CUSTOMER_NUMBER = "082 555 9871"
LEAD_NUMBER = "+27 (0)82 555 9872"


class TestGetMatchKey(FrappeTestCase):
	def test_keeps_last_digits(self):
		self.assertEqual(get_match_key("+27 82 555 0142", 9), "825550142")
		self.assertEqual(get_match_key("082 555 0142", 9), "825550142")
		self.assertEqual(get_match_key("302", 9), "302")


class TestFindParties(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise cls.skipTest(cls, "ERPNext is not installed")
		frappe.db.set_single_value("FreePBX Settings", "match_digits", 9)
		cls.customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "Phone Match Customer",
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
				"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			}
		).insert()
		contact = frappe.get_doc({"doctype": "Contact", "first_name": "Phone Match Contact"})
		contact.append("phone_nos", {"phone": CUSTOMER_NUMBER, "is_primary_mobile_no": 1})
		contact.append("links", {"link_doctype": "Customer", "link_name": cls.customer.name})
		cls.contact = contact.insert()
		cls.lead = frappe.get_doc(
			{"doctype": "Lead", "first_name": "Phone Match Lead", "mobile_no": LEAD_NUMBER}
		).insert()
		make_agent("matcher@freepbx.test", "9341")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_finds_customer_through_its_contact(self):
		parties = find_parties("+27825559871")
		found = [(party["doctype"], party["name"]) for party in parties]
		self.assertEqual(found[0], ("Customer", self.customer.name))
		self.assertIn(("Contact", self.contact.name), found)
		self.assertEqual(parties[0]["title"], "Phone Match Customer")

	def test_finds_lead_on_its_own_number(self):
		found = [(party["doctype"], party["name"]) for party in find_parties("0825559872")]
		self.assertIn(("Lead", self.lead.name), found)

	def test_lead_is_the_party_under_its_own_contact(self):
		frappe.set_user("matcher@freepbx.test")
		result = api.start_call("0825559872", "Outgoing")
		self.assertEqual(result["party"]["name"], self.lead.name)
		self.assertEqual(result["contact"]["title"], "Phone Match Lead")

	def test_short_number_matches_nobody(self):
		self.assertEqual(find_parties("302"), [])

	def test_start_call_links_the_parties(self):
		frappe.set_user("matcher@freepbx.test")
		result = api.start_call("+27825559871", "Outgoing")
		self.assertEqual(
			result["party"],
			{"doctype": "Customer", "name": self.customer.name, "title": "Phone Match Customer"},
		)
		self.assertEqual(result["contact"]["name"], self.contact.name)
		self.assertEqual(result["match_digits"], 9)
		links = frappe.get_all("Dynamic Link", filters={"parent": result["name"]}, pluck="link_name")
		self.assertIn(self.customer.name, links)
		self.assertIn(self.contact.name, links)


class TestFindCrmParties(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_crm_installed():
			raise cls.skipTest(cls, "CRM is not installed")
		frappe.db.set_single_value("FreePBX Settings", "match_digits", 9)
		cls.lead = frappe.get_doc(
			{"doctype": "CRM Lead", "first_name": "Crm Phone Lead", "mobile_no": "+27 82 555 9881"}
		).insert()
		organization = frappe.get_doc({"doctype": "CRM Organization", "organization_name": "Crm Phone Org"})
		organization.insert()
		cls.deal = frappe.get_doc({"doctype": "CRM Deal", "organization": organization.name}).insert()
		# CRM fills these from the deal's primary contact when it saves, so set them directly
		cls.deal.db_set("phone", "082-555-9882")

	def get_found(self, number: str) -> list[tuple]:
		return [(party["doctype"], party["name"]) for party in find_parties(number)]

	def test_finds_crm_lead_on_mobile_no(self):
		self.assertIn(("CRM Lead", self.lead.name), self.get_found("0825559881"))

	def test_finds_crm_deal_on_phone(self):
		self.assertIn(("CRM Deal", self.deal.name), self.get_found("+27825559882"))

	def test_ignores_crm_records_when_crm_is_not_installed(self):
		with patch("freepbx.services.parties.is_crm_installed", return_value=False):
			self.assertEqual(self.get_found("0825559881"), [])
			self.assertEqual(self.get_found("0825559882"), [])
