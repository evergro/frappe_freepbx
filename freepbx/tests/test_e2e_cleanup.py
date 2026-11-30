import frappe
from frappe.tests.utils import FrappeTestCase

from freepbx.api.call_log import get_calls
from freepbx.tests.e2e_cleanup import delete_calls, delete_party, make_party

NUMBER = "0115550177"


def make_call(party_doctype: str, party: str):
	call = frappe.get_doc(
		{
			"doctype": "Call Log",
			"id": "test-" + frappe.generate_hash(length=10),
			"type": "Outgoing",
			"status": "Completed",
			"links": [{"link_doctype": party_doctype, "link_name": party}],
		}
	).insert(ignore_permissions=True)
	frappe.db.commit()
	return call


class TestEndToEndCleanup(FrappeTestCase):
	def setUp(self):
		self.party = make_party("Supplier", NUMBER)

	def tearDown(self):
		delete_party("Supplier", self.party)

	def test_deleting_a_party_keeps_the_calls_linked_to_it(self):
		other_call = make_call("Supplier", self.party)
		self.addCleanup(delete_calls, [other_call.name])
		delete_party("Supplier", self.party)
		self.assertFalse(frappe.db.exists("Supplier", self.party))
		self.assertTrue(frappe.db.exists("Call Log", other_call.name))

	def test_the_next_party_with_the_same_name_does_not_list_the_old_calls(self):
		other_call = make_call("Supplier", self.party)
		self.addCleanup(delete_calls, [other_call.name])
		contact = frappe.db.get_value(
			"Dynamic Link", {"parenttype": "Contact", "link_name": self.party}, "parent"
		)
		call = frappe.get_doc("Call Log", other_call.name)
		call.append("links", {"link_doctype": "Contact", "link_name": contact})
		call.save(ignore_permissions=True)
		delete_party("Supplier", self.party)
		self.party = make_party("Supplier", NUMBER)
		self.assertEqual(get_calls("Supplier", self.party), [])

	def test_delete_calls_removes_only_the_named_calls(self):
		own_call = make_call("Supplier", self.party)
		other_call = make_call("Supplier", self.party)
		self.addCleanup(delete_calls, [other_call.name])
		delete_calls([own_call.name])
		self.assertFalse(frappe.db.exists("Call Log", own_call.name))
		self.assertTrue(frappe.db.exists("Call Log", other_call.name))
