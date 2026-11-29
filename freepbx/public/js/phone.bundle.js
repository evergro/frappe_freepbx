// Loaded by softphone.bundle.js only for a user with an extension, so SIP.js and Vue
// are not downloaded by everyone else.
import { createApp } from "vue";
import { startPhone } from "./start_phone";
import PhonePanel from "./desk/PhonePanel.vue";

const request = (method, args = {}, { get = false } = {}) =>
	get ? frappe.call({ method, args, type: "GET" }).then((r) => r.message) : frappe.xcall(method, args);

const notify = (message, indicator = "orange") => frappe.show_alert({ message: __(message), indicator }, 5);

freepbx.start_phone = async (config) => {
	const { phone, state, started } = startPhone({ config, request, notify, useDeskDatePicker: true });
	mountPhonePanel(phone, state);
	freepbx.softphone = { call: (number) => phone.call(number), checkAudio: () => phone.checkAudio(), state };
	await started;
	return freepbx.softphone;
};

// The phone icon sits in the navbar next to the notifications bell (spec 006 decision 3).
function mountPhonePanel(phone, state) {
	const bell = document.querySelector(".navbar .dropdown-notifications");
	if (!bell) return;
	const item = document.createElement("li");
	item.className = "nav-item dropdown freepbx-nav";
	bell.before(item);
	const app = createApp(PhonePanel, {
		phone,
		state,
		openCall: (call) => frappe.set_route("Form", call.doctype, call.name),
		formatDate: (value) => (value ? frappe.datetime.prettyDate(value) : ""),
		useDeskIcon: true,
	});
	app.config.globalProperties.__ = window.__;
	app.mount(item);
}
