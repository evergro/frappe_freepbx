import frappe

OLD_DOCTYPE = "CRM Telephony Agent"


def execute():
	if not has_old_fields():
		return

	insert_missing_roles()
	agents = frappe.get_all(
		OLD_DOCTYPE,
		filters={"freepbx_extension": ("is", "set")},
		fields=["name", "user", "freepbx_extension"],
	)
	for agent in agents:
		password = frappe.get_doc(OLD_DOCTYPE, agent.name).get_password(
			"freepbx_password", raise_exception=False
		)
		move_agent(agent.user, agent.freepbx_extension, password)


def insert_missing_roles():
	"""Saving an agent adds the FreePBX Agent role, but fixtures sync only after patches."""
	for role in frappe.get_file_json(frappe.get_app_path("freepbx", "fixtures", "role.json")):
		if not frappe.db.exists("Role", role["name"]):
			frappe.get_doc(role).insert(ignore_permissions=True)


def has_old_fields() -> bool:
	return frappe.db.table_exists(OLD_DOCTYPE) and frappe.get_meta(OLD_DOCTYPE).has_field("freepbx_extension")


def move_agent(user: str, extension: str, password: str | None):
	if frappe.db.exists("FreePBX Telephony Agent", {"user": user}):
		return
	frappe.get_doc(
		{
			"doctype": "FreePBX Telephony Agent",
			"user": user,
			"extension": extension.strip(),
			"extension_password": password,
		}
	).insert(ignore_permissions=True)
