// Loaded on every Desk page. Only for a user with an extension (from boot) does it set the
// click to call handler and load the phone itself (phone.bundle.js).
frappe.provide("freepbx");

if (frappe.boot.freepbx_has_phone) {
	let resolvePhone;
	const phoneReady = new Promise((resolve) => (resolvePhone = resolve));

	// Set now: ERPNext adds the call icon to phone fields only if the handler exists when a form draws.
	frappe.phone_call.handler = (number) => phoneReady.then((phone) => phone?.call(number));

	$(document).on("app_ready", () => {
		loadPhone()
			.then(resolvePhone)
			.catch((error) => {
				resolvePhone(null);
				console.error("FreePBX: the phone did not start", error);
			});
	});
}

async function loadPhone() {
	const config = await frappe.xcall("freepbx.api.softphone.get_sip_config");
	if (!config?.configured) return null;
	await frappe.require(["phone.bundle.js", "phone.bundle.css"]);
	return freepbx.start_phone(config);
}
