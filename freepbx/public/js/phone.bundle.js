// Loaded by softphone.bundle.js only for a user with an extension, so SIP.js and Vue
// are not downloaded by everyone else.
import { createApp, reactive } from "vue";
import { createState, Softphone } from "./softphone/phone";
import SoftphoneCard from "./desk/SoftphoneCard.vue";

const api = {
	startCall: (number, direction) => frappe.xcall("freepbx.api.call_log.start_call", { number, direction }),
	updateCall: (call_id, status) => frappe.xcall("freepbx.api.call_log.update_call", { call_id, status }),
};

freepbx.start_phone = async (config) => {
	const state = reactive(createState());
	const notify = (message) => frappe.show_alert({ message: __(message), indicator: "orange" }, 5);
	const phone = new Softphone({ api: { ...api, getConfig: async () => config }, state, notify });
	const app = createApp(SoftphoneCard, { phone, state });
	app.config.globalProperties.__ = window.__;
	app.mount(document.body.appendChild(document.createElement("div")));
	freepbx.softphone = { call: (number) => phone.call(number), state };
	await phone.start();
};
