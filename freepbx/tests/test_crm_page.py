import unittest

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import set_request
from frappe.website.path_resolver import PathResolver
from frappe.website.serve import get_response_content

from freepbx.crm_page import CRMPage, add_softphone
from freepbx.freepbx.doctype.freepbx_telephony_agent.test_freepbx_telephony_agent import make_agent
from freepbx.services.apps import is_crm_installed

CRM_BUNDLE = 'src="/assets/crm/frontend/assets/index-'
OUR_SCRIPT = "/assets/freepbx/dist/js/crm_softphone.bundle."
OUR_STYLE = "/assets/freepbx/dist/css/crm_softphone_theme.bundle."


class TestCRMPage(FrappeTestCase):
	"""CRM's get_context commits, so this class puts back what it changes itself."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		if not is_crm_installed():
			raise unittest.SkipTest("CRM is not installed")
		cls.was_enabled = frappe.db.get_single_value("FreePBX Settings", "enabled")
		cls.was_confirming = frappe.db.get_single_value("FreePBX Settings", "confirm_before_calling")
		cls.agent = None
		if not frappe.db.exists("FreePBX Telephony Agent", {"user": "Administrator"}):
			cls.agent = make_agent("Administrator", "9331").name
		set_calling(1)

	@classmethod
	def tearDownClass(cls):
		frappe.set_user("Administrator")
		if cls.agent:
			frappe.delete_doc("FreePBX Telephony Agent", cls.agent, force=True)
		set_calling(cls.was_enabled)
		# CRM's get_context already committed the setup, so the clean-up must be committed too.
		frappe.db.commit()  # nosemgrep
		super().tearDownClass()

	def tearDown(self):
		frappe.db.set_single_value("FreePBX Settings", "confirm_before_calling", self.was_confirming)
		set_calling(1)

	def test_crm_paths_use_our_renderer(self):
		for path in ("crm", "crm/leads/CRM-LEAD-0001", "crm/deals/view/list"):
			self.assertIsInstance(get_renderer(path), CRMPage, path)

	def test_other_paths_keep_their_renderer(self):
		for path in ("login", "crm-form/x", "app/lead"):
			self.assertNotIsInstance(get_renderer(path), CRMPage, path)

	def test_page_has_crm_and_our_script_once(self):
		html = render("/crm/leads/CRM-LEAD-0001")
		self.assertEqual(html.count(CRM_BUNDLE), 1)
		self.assertEqual(html.count(OUR_SCRIPT), 1)
		self.assertEqual(html.count(OUR_STYLE), 1)
		self.assertLess(html.index(OUR_SCRIPT), html.rindex("</body>"))

	def test_page_without_calling_has_no_softphone(self):
		set_calling(0)
		html = render("/crm")
		self.assertEqual(html.count(CRM_BUNDLE), 1)
		self.assertNotIn(OUR_SCRIPT, html)

	def test_adds_before_the_last_body_end(self):
		html = add_softphone("<html><body><p>&lt;/body&gt;</p></body></html>")
		self.assertTrue(html.endswith("></script></body></html>"))
		self.assertLess(html.index("frappe.dom"), html.index("crm_softphone.bundle"))

	def test_script_carries_crm_version_and_confirm_setting(self):
		from crm import __version__

		frappe.db.set_single_value("FreePBX Settings", "confirm_before_calling", 0)
		frappe.clear_document_cache("FreePBX Settings", "FreePBX Settings")
		html = add_softphone("<body></body>")
		self.assertIn(f'data-crm-version="{__version__}"', html)
		self.assertIn('data-confirm-before-calling="0"', html)

	def test_page_without_body_end_fails_loudly(self):
		with self.assertRaises(frappe.ValidationError):
			add_softphone("<html></html>")


def set_calling(enabled: int):
	frappe.db.set_single_value("FreePBX Settings", "enabled", enabled)
	frappe.clear_document_cache("FreePBX Settings", "FreePBX Settings")


def get_renderer(path: str):
	"""Route rules (CRM's /crm/<path> to crm) are applied only inside a request."""
	set_request(method="GET", path="/" + path)
	_endpoint, renderer = PathResolver(path).resolve()
	return renderer


def render(path: str) -> str:
	set_request(method="GET", path=path)
	return get_response_content(path)
