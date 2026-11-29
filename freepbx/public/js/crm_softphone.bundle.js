// Added to CRM's own /crm page by freepbx.crm_page, only for a user with an extension (spec 008).
// It starts the same phone and card as Desk.
import { notify } from "./crm/alert";
import { waitForCrmApp } from "./crm/crm_app";
import { request } from "./crm/request";
import { startPhone } from "./start_phone";

// Until spec 011 retires our CRM fork, its own phone would register the same extension. Its
// setup stops when this flag is set, and this script runs before CRM's app.
window.__freepbxActive = true;

waitForCrmApp()
	.then(start)
	.catch((error) => console.error("FreePBX: the phone did not start on /crm", error));

async function start() {
	const config = await request("freepbx.api.softphone.get_sip_config");
	if (!config?.configured) return;
	const { phone, state, started } = startPhone({ config, request, notify, useDeskDatePicker: false });
	window.freepbx = { softphone: { call: (number) => phone.call(number), state } };
	await started;
}
