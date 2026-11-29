import frappe

from freepbx.services.call_log import get_call_doctype

MAX_LIMIT = 20
CALL_LOG_FIELDS = ["name", "type", "status", "from", "to", "start_time", "type_of_call"]
CRM_FIELDS = ["name", "type", "status", "from", "to", "start_time", "reference_doctype", "reference_docname"]


def get_recent_calls(user: str, limit: int = 5) -> list[dict]:
	"""The user's own latest calls for the phone panel, newest first."""
	limit = min(max(int(limit), 1), MAX_LIMIT)
	if get_call_doctype() == "Call Log":
		return get_call_log_calls(user, limit)
	return get_crm_calls(user, limit)


def get_call_log_calls(user: str, limit: int) -> list[dict]:
	rows = frappe.get_all(
		"Call Log",
		filters={"employee_user_id": user},
		fields=CALL_LOG_FIELDS,
		order_by="start_time desc, creation desc",
		limit=limit,
	)
	links = get_call_log_links([row.name for row in rows])
	return [
		get_recent_call(
			"Call Log",
			row,
			links.get(row.name),
			needs_outcome=row.status == "Completed" and not row.type_of_call,
		)
		for row in rows
	]


def get_crm_calls(user: str, limit: int) -> list[dict]:
	rows = frappe.get_all(
		"CRM Call Log",
		filters={"telephony_medium": "FreePBX"},
		or_filters={"caller": user, "receiver": user},
		fields=CRM_FIELDS,
		order_by="start_time desc, creation desc",
		limit=limit,
	)
	return [
		get_recent_call("CRM Call Log", row, (row.reference_doctype, row.reference_docname)) for row in rows
	]


def get_call_log_links(names: list[str]) -> dict:
	"""The person each call is linked to: its Contact if it has one, else the first link."""
	if not names:
		return {}
	links = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Call Log", "parent": ("in", names)},
		fields=["parent", "link_doctype", "link_name"],
		order_by="idx asc",
	)
	chosen = {}
	for link in links:
		if link.parent not in chosen or link.link_doctype == "Contact":
			chosen[link.parent] = (link.link_doctype, link.link_name)
	return chosen


def get_recent_call(doctype: str, row, link: tuple | None, needs_outcome: bool = False) -> dict:
	return {
		"doctype": doctype,
		"name": row.name,
		"direction": row.type,
		"status": row.status,
		"number": row.get("to") if row.type == "Outgoing" else row.get("from"),
		"start_time": row.start_time,
		"title": get_link_title(link),
		"needs_outcome": needs_outcome,
	}


def get_link_title(link: tuple | None) -> str | None:
	doctype, name = link or (None, None)
	if not doctype or not name:
		return None
	title_field = frappe.get_meta(doctype).get_title_field()
	return frappe.db.get_value(doctype, name, title_field) or name
