import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_to_date, now_datetime

from freepbx.api.call_log import get_calls
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_user
from freepbx.services.apps import is_erpnext_installed


def make_customer(name: str):
	return frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": name,
			"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
			"territory": frappe.db.get_value("Territory", {"is_group": 0}),
		}
	).insert()


def make_call(minutes_ago: int, links: list[tuple[str, str]], status: str = "Completed"):
	call = frappe.get_doc(
		{
			"doctype": "Call Log",
			"id": "test-" + frappe.generate_hash(length=10),
			"type": "Outgoing",
			"status": status,
			"from": "9351",
			"to": "0825550000",
			"medium": "9351",
			"start_time": add_to_date(now_datetime(), minutes=-minutes_ago),
		}
	)
	for doctype, name in links:
		call.append("links", {"link_doctype": doctype, "link_name": name})
	return call.insert(ignore_permissions=True).name


class TestGetCalls(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_erpnext_installed():
			raise cls.skipTest(cls, "ERPNext is not installed")
		cls.customer = make_customer("Calls Tab Customer").name
		other = make_customer("Calls Tab Other").name
		contact = frappe.get_doc({"doctype": "Contact", "first_name": "Calls Tab Contact"})
		contact.append("links", {"link_doctype": "Customer", "link_name": cls.customer})
		cls.contact = contact.insert().name
		cls.on_customer = make_call(30, [("Customer", cls.customer)])
		cls.on_contact = make_call(10, [("Contact", cls.contact)])
		cls.on_both = make_call(20, [("Customer", cls.customer), ("Contact", cls.contact)])
		cls.on_other = make_call(5, [("Customer", other)])

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_customer_shows_its_calls_and_its_contacts_newest_first(self):
		names = [call.name for call in get_calls("Customer", self.customer)]
		self.assertEqual(names, [self.on_contact, self.on_both, self.on_customer])

	def test_contact_shows_only_its_own_calls(self):
		names = [call.name for call in get_calls("Contact", self.contact)]
		self.assertEqual(names, [self.on_contact, self.on_both])

	def test_pages(self):
		first = get_calls("Customer", self.customer, limit=2, start=0)
		rest = get_calls("Customer", self.customer, limit=2, start=2)
		self.assertEqual(
			[call.name for call in first + rest], [self.on_contact, self.on_both, self.on_customer]
		)

	def test_user_without_read_gets_permission_error(self):
		frappe.set_user(make_user("no-customer-read@freepbx.test"))
		with self.assertRaises(frappe.PermissionError):
			get_calls("Customer", self.customer)

	def test_other_doctypes_are_refused(self):
		with self.assertRaises(frappe.ValidationError):
			get_calls("User", "Administrator")
