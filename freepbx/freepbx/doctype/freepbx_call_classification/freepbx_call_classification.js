// The ToDo "Classify this number" opens this form (spec 010).
frappe.ui.form.on("FreePBX Call Classification", {
	refresh(frm) {
		if (frm.doc.status !== "Open") return;
		frm.add_custom_button(__("Disregard"), () =>
			frappe.confirm(__("Never ask about {0} again? Its calls stay logged.", [frm.doc.display_number]), async () => {
				await frappe.xcall("freepbx.api.classification.disregard_number", { classification_name: frm.doc.name });
				frm.reload_doc();
			})
		);
	},
});
