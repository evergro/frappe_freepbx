import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.tests.utils import FrappeTestCase

from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_user
from freepbx.patches.v0_3 import remove_crm_freepbx_medium as patch
from freepbx.services.apps import is_crm_installed

USER = "crm-medium@freepbx.test"


class TestRemoveCrmFreepbxMedium(FrappeTestCase):
	def setUp(self):
		if not is_crm_installed():
			self.skipTest("CRM is not installed")
		self.standard = frappe.db.get_value(
			"DocField", {"parent": patch.DOCTYPE, "fieldname": patch.FIELD}, "options"
		).split("\n")
		options = [*self.standard, patch.MEDIUM] if patch.MEDIUM not in self.standard else self.standard
		# Our CRM fork's doctype repeats a fieldname, which full validation rejects.
		make_property_setter(
			patch.DOCTYPE,
			patch.FIELD,
			"options",
			"\n".join(options),
			"Text",
			validate_fields_for_doctype=False,
		)
		frappe.clear_cache(doctype=patch.DOCTYPE)
		frappe.get_doc(
			{"doctype": patch.DOCTYPE, "user": make_user(USER), patch.FIELD: patch.MEDIUM}
		).insert()

	def tearDown(self):
		frappe.db.rollback()
		frappe.clear_cache(doctype=patch.DOCTYPE)

	def test_option_is_gone_unless_crm_lists_it(self):
		patch.execute()
		self.assertEqual(patch.MEDIUM in patch.get_options(), patch.MEDIUM in self.standard)
		self.assertFalse(
			frappe.db.exists("Property Setter", {"doc_type": patch.DOCTYPE, "field_name": patch.FIELD})
		)

	def test_saved_medium_is_cleared_only_when_the_option_is_gone(self):
		patch.execute()
		value = frappe.db.get_value(patch.DOCTYPE, USER, patch.FIELD)
		self.assertEqual(value, patch.MEDIUM if patch.MEDIUM in self.standard else None)

	def test_running_twice_changes_nothing_more(self):
		patch.execute()
		patch.execute()
		self.assertEqual(patch.MEDIUM in patch.get_options(), patch.MEDIUM in self.standard)

	def test_migrate_does_not_add_it_back(self):
		from freepbx.install import setup_crm

		patch.execute()
		setup_crm()
		frappe.clear_cache(doctype=patch.DOCTYPE)
		self.assertEqual(patch.MEDIUM in patch.get_options(), patch.MEDIUM in self.standard)
