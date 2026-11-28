// Loaded on every Desk page. It asks once whether this user has an extension, and only
// then loads the phone itself (phone.bundle.js).
frappe.provide("freepbx");

async function loadPhone() {
	const config = await frappe.xcall("freepbx.api.softphone.get_sip_config");
	if (!config?.configured) return;
	await frappe.require(["phone.bundle.js", "phone.bundle.css"]);
	await freepbx.start_phone(config);
}

$(document).on("app_ready", () => {
	loadPhone().catch((error) => console.error("FreePBX: the phone did not start", error));
});
