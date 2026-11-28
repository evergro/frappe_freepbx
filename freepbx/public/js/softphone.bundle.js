// Loaded on every Desk page. Only for a user with an extension (from boot) does it take over
// click to call (ERPNext's phone icons and every tel: link) and load the phone (phone.bundle.js).
frappe.provide("freepbx");

if (frappe.boot.freepbx_has_phone) {
	let resolvePhone;
	const phoneReady = new Promise((resolve) => (resolvePhone = resolve));
	const dial = (number) => confirmCall(number).then((ok) => ok && phoneReady.then((phone) => phone?.call(number)));

	// Set now: ERPNext adds the call icon to phone fields only if the handler exists when a form draws.
	frappe.phone_call.handler = dial;
	document.addEventListener("click", (event) => onTelLinkClick(event, dial), true);

	$(document).on("app_ready", () => {
		loadPhone()
			.then(resolvePhone)
			.catch((error) => {
				resolvePhone(null);
				console.error("FreePBX: the phone did not start", error);
			});
	});
}

function onTelLinkClick(event, dial) {
	const link = event.target.closest?.('a[href^="tel:"]');
	if (!link) return;
	event.preventDefault();
	event.stopPropagation();
	dial(decodeURIComponent(link.getAttribute("href").slice(4)));
}

function confirmCall(number) {
	if (!frappe.boot.freepbx_confirm_before_calling) return Promise.resolve(true);
	return new Promise((resolve) => {
		const message = __("Call {0}?", [frappe.utils.escape_html(number)]);
		frappe.confirm(message, () => resolve(true), () => resolve(false), __("Call"), __("Cancel"));
	});
}

async function loadPhone() {
	const config = await frappe.xcall("freepbx.api.softphone.get_sip_config");
	if (!config?.configured) return null;
	await frappe.require(["phone.bundle.js", "phone.bundle.css"]);
	return freepbx.start_phone(config);
}
