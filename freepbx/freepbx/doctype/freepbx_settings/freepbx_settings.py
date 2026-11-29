import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import frappe
from frappe import _
from frappe.model.document import Document


class FreePBXSettings(Document):
	def validate(self):
		self.pbx_domain = (self.pbx_domain or "").strip().lower()
		self.wss_url = (self.wss_url or "").strip()
		self.validate_transfer_targets()
		self.validate_dnd_codes()
		self.validate_cdr_time_zone()

		if not self.enabled:
			return

		if not self.pbx_domain:
			frappe.throw(_("PBX Domain is required when FreePBX is enabled."))

		if not self.wss_url:
			self.wss_url = f"wss://{self.pbx_domain}:8089/ws"

		if not self.wss_url.startswith("wss://"):
			frappe.throw(
				_("The WebSocket URL must start with wss:// (browsers block plain ws:// on HTTPS sites).")
			)

		for field in ("country_code", "national_prefix", "international_prefix"):
			value = (self.get(field) or "").strip()
			if value and not value.isdigit():
				frappe.throw(_("{0} must contain digits only.").format(self.meta.get_label(field)))
			self.set(field, value)

	def validate_dnd_codes(self):
		for field in ("dnd_on_code", "dnd_off_code", "dnd_toggle_code"):
			code = (self.get(field) or "").strip()
			if code and not re.fullmatch(r"[0-9*#]+", code):
				frappe.throw(_("{0} may contain only digits, * and #.").format(_(self.meta.get_label(field))))
			self.set(field, code)

	def validate_transfer_targets(self):
		for row in self.transfer_targets:
			row.number = (row.number or "").strip()
			if not re.fullmatch(r"[0-9*#]+", row.number):
				frappe.throw(
					_("Transfer target {0}: the number may contain only digits, * and #.").format(row.label)
				)

	def validate_cdr_time_zone(self):
		self.cdr_time_zone = (self.cdr_time_zone or "UTC").strip()
		try:
			ZoneInfo(self.cdr_time_zone)
		except (ZoneInfoNotFoundError, ValueError):
			frappe.throw(
				_("PBX Time Zone {0} is not a time zone, for example UTC.").format(self.cdr_time_zone)
			)
