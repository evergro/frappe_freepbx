"""The app's Module Def was made as `Freepbx` while every doctype says `FreePBX`. MariaDB matches
the two, but Frappe's module checks in Python do not, so a workspace in the module was hidden from
everyone without the Workspace Manager role (spec 012). Safe to run twice."""

import frappe


def execute():
	frappe.db.sql(
		"""update `tabModule Def` set name = 'FreePBX', module_name = 'FreePBX'
		where binary name = 'Freepbx'"""
	)
	frappe.clear_cache()
