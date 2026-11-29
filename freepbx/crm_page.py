import frappe
from frappe import _
from frappe.utils import escape_html
from frappe.utils.jinja_globals import bundled_asset
from frappe.website.page_renderers.base_renderer import BaseRenderer
from frappe.website.page_renderers.template_page import TemplatePage

from freepbx.boot import has_phone
from freepbx.services.apps import is_crm_installed

CRM_ENDPOINT = "crm"

# Frappe's build puts a bundle's Vue styles in with `frappe.dom.set_style`, which only Desk has.
STYLE_SHIM = (
	"<script>window.frappe=window.frappe||{};frappe.dom=frappe.dom||{set_style(css){"
	"const style=document.createElement('style');style.textContent=css;document.head.appendChild(style)}};</script>"
)


class CRMPage(BaseRenderer):
	"""CRM's own /crm page, plus our softphone for a user with an extension (spec 008).

	CRM's route rule has already turned /crm/leads/<name> into the endpoint `crm`."""

	def can_render(self) -> bool:
		return self.path == CRM_ENDPOINT and is_crm_installed()

	def render(self):
		response = TemplatePage(self.path, self.http_status_code).render()
		if response.status_code == 200 and has_phone(frappe.session.user):
			response.set_data(add_softphone(response.get_data(as_text=True)))
		return response


def add_softphone(html: str) -> str:
	head, body_end, tail = html.rpartition("</body>")
	if not body_end:
		frappe.throw(_("FreePBX: CRM's page has no </body>, so the softphone cannot be added"))
	return head + get_softphone_tags() + body_end + tail


def get_softphone_tags() -> str:
	"""The CRM version goes in the error the bridge logs when CRM's Call buttons cannot be
	found (decision 5); the confirm setting is the same one Desk's call icons follow."""
	from crm import __version__ as crm_version

	confirm = int(bool(frappe.get_cached_doc("FreePBX Settings").confirm_before_calling))
	return (
		f'<link rel="stylesheet" href="{bundled_asset("crm_softphone_theme.bundle.css")}">'
		f"{STYLE_SHIM}"
		f'<script src="{bundled_asset("crm_softphone.bundle.js")}"'
		f' data-crm-version="{escape_html(crm_version)}" data-confirm-before-calling="{confirm}"></script>'
	)
