import frappe


def is_erpnext_installed() -> bool:
	return "erpnext" in frappe.get_installed_apps()


def is_crm_installed() -> bool:
	return "crm" in frappe.get_installed_apps()
