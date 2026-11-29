// Added to CRM's own /crm page by freepbx.crm_page, only for a user with an extension (spec 008).
// It starts the same phone and card as Desk, and points CRM's Call buttons at it.
import { notify } from "./crm/alert";
import { connectCallButtons, findCallStore } from "./crm/bridge";
import { waitFor, waitForCrmApp } from "./crm/crm_app";
import { request } from "./crm/request";
import { startPhone } from "./start_phone";

const options = document.currentScript?.dataset || {};

// Until spec 011 retires our CRM fork, its own phone would register the same extension. Its
// setup stops when this flag is set, and this script runs before CRM's app.
window.__freepbxActive = true;

waitForCrmApp()
	.then(start)
	.catch((error) => console.error("FreePBX: the phone did not start on /crm", error));

async function start(app) {
	const config = await request("freepbx.api.softphone.get_sip_config");
	if (!config?.configured) return;
	const { phone, state, started } = startPhone({ config, request, notify, useDeskDatePicker: false });
	window.freepbx = { softphone: { call: (number) => phone.call(number), state } };
	connect(app, phone);
	await started;
}

// Decision 5: when a CRM upgrade moves the buttons' hook, say so and keep the phone working.
function connect(app, phone) {
	const dial = (number) => {
		if (options.confirmBeforeCalling === "1" && !window.confirm(__("Call {0}?", [number]))) return;
		phone.call(number);
	};
	waitFor(() => findCallStore(app), "CRM's call store")
		.then((store) => connectCallButtons(store, dial))
		.catch(() => console.error(`FreePBX: CRM call buttons not found, CRM version ${options.crmVersion || "unknown"}`));
}
