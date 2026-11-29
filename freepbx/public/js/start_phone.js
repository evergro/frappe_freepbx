// Starts the phone and its card the same way in Desk and on /crm. The page passes how to reach
// the server (`request`), how to show a message (`notify`) and which date picker the card uses.
import { createApp, reactive } from "vue";
import { createApi } from "./softphone/api";
import { createState, Softphone } from "./softphone/phone";
import { TabLock } from "./softphone/tab_lock";
import SoftphoneCard from "./desk/SoftphoneCard.vue";

export function startPhone({ config, request, notify, useDeskDatePicker }) {
	const state = reactive(createState());
	const api = { ...createApi(request), getConfig: async () => config };
	const phone = new Softphone({ api, state, notify });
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

	const app = createApp(SoftphoneCard, { phone, state, useHere, notify, useDeskDatePicker });
	app.config.globalProperties.__ = window.__;
	app.mount(document.body.appendChild(document.createElement("div")));

	// `started` settles once the phone has registered (or not), so the page can expose the
	// phone straight away, as Desk did before this was shared.
	let started = Promise.resolve();
	if (lock.tryAcquire()) started = hold();
	else state.otherTab = true;
	return { phone, state, started };
}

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
