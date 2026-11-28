// Customer and Supplier show the primary contact's mobile as a Read Only field, which never gets
// ERPNext's call icon (spec 002, phase 0). Add the same icon next to it.

// Frappe runs this file once per doctype that lists it, so register only the first time.
if (!window.freepbx_mobile_call_button_ready) {
	window.freepbx_mobile_call_button_ready = true;

	["Customer", "Supplier"].forEach((doctype) => {
		frappe.ui.form.on(doctype, {
			refresh(frm) {
				const field = frm.fields_dict.mobile_no;
				const number = frm.doc.mobile_no;
				if (!frappe.phone_call.handler || !field || !number) return;

				const value = field.$wrapper.find(".control-value");
				if (value.find(".phone-btn").length) return;
				$(`<span class="phone-btn">
					<a class="btn-open no-decoration" title="${__("Make a call")}">${frappe.utils.icon("call")}</a>
				</span>`)
					.appendTo(value)
					.on("click", () => frappe.phone_call.handler(number, frm));
			},
		});
	});
}
