// The phone icon and panel from spec 006, in CRM's top header (spec 008 decision 9). CRM's
// AppHeader has an empty `#app-header` that pages fill with their breadcrumbs; our icon goes
// right after it. When CRM draws its layout again, the icon is put back.
import { createApp } from "vue";
import PhonePanel from "../desk/PhonePanel.vue";
import { formatCallDate } from "./format_date";
import { waitFor } from "./crm_app";

const HEADER = "#app-header";

export function mountPhonePanel(crmApp, phone, state) {
	const item = document.createElement("div");
	item.className = "freepbx-crm-nav";
	const panel = createApp(PhonePanel, {
		phone,
		state,
		openCall: () => crmApp.config.globalProperties.$router.push({ name: "Call Logs" }),
		formatDate: formatCallDate,
	});
	panel.config.globalProperties.__ = window.__;
	panel.mount(item);

	const place = () => {
		const header = document.querySelector(HEADER);
		if (header && header.nextElementSibling !== item) header.after(item);
	};
	waitFor(() => document.querySelector(HEADER), "CRM's header")
		.then(() => {
			place();
			new MutationObserver(() => item.isConnected || place()).observe(document.body, { childList: true, subtree: true });
		})
		.catch(() => console.error("FreePBX: CRM's header not found, so the phone icon is not shown"));
}
