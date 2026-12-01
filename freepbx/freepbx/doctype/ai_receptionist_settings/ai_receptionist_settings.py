import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_url

OPENAI_SIP_HOST = "sip.api.openai.com"
WEBHOOK_METHOD = "freepbx.api.ai_receptionist.receive_event"
# POPIA: the caller must hear that it is an AI assistant and that the call is recorded
REQUIRED_WORDS = {"AI": r"\bAI\b", "recorded": r"\brecorded\b"}


class AIReceptionistSettings(Document):
	def validate(self):
		self.openai_project_id = (self.openai_project_id or "").strip()
		self.validate_greeting()
		self.validate_spending_cap()
		self.sip_uri = get_sip_uri(self.openai_project_id)
		self.webhook_url = get_url(f"/api/method/{WEBHOOK_METHOD}")

	def validate_greeting(self):
		missing = [
			word for word, pattern in REQUIRED_WORDS.items() if not re.search(pattern, self.greeting or "")
		]
		if missing:
			frappe.throw(
				_(
					"The greeting must tell the caller it is an AI assistant and that the call is recorded. Add: {0}"
				).format(", ".join(missing))
			)

	def validate_spending_cap(self):
		if (self.monthly_spending_cap or 0) < 0:
			frappe.throw(_("The monthly spending cap cannot be below 0."))


def get_sip_uri(project_id: str) -> str:
	return f"sip:{project_id}@{OPENAI_SIP_HOST};transport=tls" if project_id else ""
