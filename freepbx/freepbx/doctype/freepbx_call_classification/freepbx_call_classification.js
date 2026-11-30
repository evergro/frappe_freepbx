// The ToDo "Classify this number" opens this form (spec 010).
frappe.ui.form.on("FreePBX Call Classification", {
	refresh(frm) {
		if (frm.doc.status !== "Open") return;
		// Customer and Supplier exist only with ERPNext (decision 5)
		const choices = frappe.boot.versions.erpnext ? ["Lead", "Customer", "Supplier"] : ["Lead"];
		choices.forEach((choice) => frm.add_custom_button(__(choice), () => classify(frm, choice), __("Classify")));
		frm.add_custom_button(__("Disregard"), () =>
			frappe.confirm(__("Never ask about {0} again? Its calls stay logged.", [frm.doc.display_number]), async () => {
				await frappe.xcall("freepbx.api.classification.disregard_number", { classification_name: frm.doc.name });
				frm.reload_doc();
			})
		);
	},
});

function classify(frm, choice) {
	const canPick = choice !== "Lead";
	const dialog = new frappe.ui.Dialog({
		title: __("{0} for {1}", [__(choice), frm.doc.display_number]),
		fields: [
			canPick && {
				fieldname: "existing",
				fieldtype: "Link",
				options: choice,
				label: __("Existing {0}", [__(choice)]),
				description: __("Pick one to add this number to its contact, or leave empty to make a new one."),
			},
			{
				fieldname: "name",
				fieldtype: "Data",
				label: choice === "Lead" ? __("Their name") : __("New {0} name", [__(choice)]),
				depends_on: canPick ? "eval:!doc.existing" : undefined,
				mandatory_depends_on: canPick ? "eval:!doc.existing" : undefined,
				reqd: !canPick,
			},
		].filter(Boolean),
		primary_action_label: __("Save"),
		async primary_action(values) {
			const result = await frappe.xcall("freepbx.api.classification.classify_number", {
				classification_name: frm.doc.name,
				classify_as: choice,
				name: values.name || "",
				existing: values.existing || "",
			});
			dialog.hide();
			frappe.show_alert({ message: __("{0} {1} now has this number and its calls", [__(result.doctype), result.title]), indicator: "green" });
			frm.reload_doc();
		},
	});
	dialog.show();
}
