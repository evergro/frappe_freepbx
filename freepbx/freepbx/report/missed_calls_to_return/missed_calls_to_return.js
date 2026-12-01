// Copyright (c) 2026, Evergro Digital and contributors
// For license information, please see license.txt

frappe.query_reports["Missed Calls to Return"] = {
	filters: [
		{
			fieldname: "days",
			label: __("Missed in the last (days)"),
			fieldtype: "Int",
			default: 7,
			reqd: 1,
		},
	],
};
