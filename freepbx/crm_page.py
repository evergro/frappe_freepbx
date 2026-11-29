import frappe
from frappe import _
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
	tags = (
		f'<link rel="stylesheet" href="{bundled_asset("crm_softphone_theme.bundle.css")}">'
		f"{STYLE_SHIM}"
		f'<script src="{bundled_asset("crm_softphone.bundle.js")}"></script>'
	)
	head, body_end, tail = html.rpartition("</body>")
	if not body_end:
		frappe.throw(_("FreePBX: CRM's page has no </body>, so the softphone cannot be added"))
	return head + tags + body_end + tail
