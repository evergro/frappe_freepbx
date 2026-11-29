// Loaded by softphone.bundle.js only for a user with an extension, so SIP.js and Vue
// are not downloaded by everyone else.
import { createApp, reactive } from "vue";
import { createState, Softphone } from "./softphone/phone";
import { TabLock } from "./softphone/tab_lock";
import SoftphoneCard from "./desk/SoftphoneCard.vue";
import PhonePanel from "./desk/PhonePanel.vue";

const api = {
	startCall: (number, direction) => frappe.xcall("freepbx.api.call_log.start_call", { number, direction }),
	updateCall: (call_id, status) => frappe.xcall("freepbx.api.call_log.update_call", { call_id, status }),
	addTask: (call_id, title, due_date) => frappe.xcall("freepbx.api.call_log.add_task", { call_id, title, due_date: due_date || "" }),
	getTransferTargets: () => frappe.call({ method: "freepbx.api.softphone.get_transfer_targets", type: "GET" }).then((r) => r.message),
	setAvailability: (status) => frappe.xcall("freepbx.api.softphone.set_availability", { status }),
	getRecentCalls: (limit) => frappe.call({ method: "freepbx.api.call_log.get_my_recent_calls", type: "GET", args: { limit } }).then((r) => r.message),
	saveWrapUp: (call_id, notes, outcome) => frappe.xcall("freepbx.api.call_log.save_wrap_up", { call_id, notes, outcome: outcome || "" }),
};

freepbx.start_phone = async (config) => {
	const state = reactive(createState());
	const notify = (message) => frappe.show_alert({ message: __(message), indicator: "orange" }, 5);
	const phone = new Softphone({ api: { ...api, getConfig: async () => config }, state, notify });
	const lock = new TabLock({ storage: localStorage });
	const hold = () => {
		state.otherTab = false;
		return phone.start();
	};
	const useHere = () => {
		lock.take();
		return hold();
	};
	watchOtherTabs(lock, phone, state, hold);

	const app = createApp(SoftphoneCard, { phone, state, useHere });
	app.config.globalProperties.__ = window.__;
	app.mount(document.body.appendChild(document.createElement("div")));
	mountPhonePanel(phone, state);
	freepbx.softphone = { call: (number) => phone.call(number), checkAudio: () => phone.checkAudio(), state };

	if (lock.tryAcquire()) await hold();
	else state.otherTab = true;
	return freepbx.softphone;
};

function watchOtherTabs(lock, phone, state, hold) {
	window.addEventListener("storage", (event) => {
		const change = lock.getChange(event);
		if (change === "lost") {
			state.otherTab = true;
			phone.stop();
		} else if (change === "free" && lock.tryAcquire()) {
			hold();
		}
	});
	window.addEventListener("pagehide", () => lock.release());
}

// The phone icon sits in the navbar next to the notifications bell (spec 006 decision 3).
function mountPhonePanel(phone, state) {
	const bell = document.querySelector(".navbar .dropdown-notifications");
	if (!bell) return;
	const item = document.createElement("li");
	item.className = "nav-item dropdown freepbx-nav";
	bell.before(item);
	const app = createApp(PhonePanel, { phone, state });
	app.config.globalProperties.__ = window.__;
	app.mount(item);
}
