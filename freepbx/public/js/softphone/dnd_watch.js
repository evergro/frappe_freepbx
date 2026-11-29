// Follows DND set outside Frappe, for example *78 on a desk phone (spec 006 decision 1a).
// FreePBX's donotdisturb module has the hint _*76X. => Custom:DEVDND<ext>: busy while DND is
// on. Asterisk reports busy as a "confirmed" dialog, and anything else as no dialog or
// "terminated".
import { Subscriber, SubscriptionState, UserAgent } from "sip.js";

const EXPIRES_SECONDS = 600;

// "Away", "Available", or null when the body is not dialog-info.
export function getDndStatus(body) {
	if (!/<dialog-info/i.test(body || "")) return null;
	const state = body.match(/<state[^>]*>\s*([a-z]+)\s*<\/state>/i)?.[1]?.toLowerCase();
	return state === "confirmed" ? "Away" : "Available";
}

export class DndWatch {
	constructor(phone) {
		this.phone = phone;
		this.subscriber = null;
	}

	get state() {
		return this.phone.state;
	}

	// Called on every registration, so a reconnect subscribes again.
	start() {
		if (this.subscriber && this.subscriber.state !== SubscriptionState.Terminated) return;
		const { config, userAgent } = this.phone;
		const target = UserAgent.makeURI(`sip:${config.dnd_toggle_code}${config.extension}@${config.domain}`);
		this.subscriber = new Subscriber(userAgent, target, "dialog", {
			expires: EXPIRES_SECONDS,
			extraHeaders: ["Accept: application/dialog-info+xml"],
		});
		this.subscriber.delegate = { onNotify: (notification) => this.onNotify(notification) };
		this.subscriber.subscribe().catch((error) => this.phone.log(`Could not follow DND: ${error.message}`));
	}

	stop() {
		const subscriber = this.subscriber;
		this.subscriber = null;
		if (subscriber && subscriber.state !== SubscriptionState.Terminated) subscriber.unsubscribe().catch(() => {});
	}

	// A change the user just made from the panel is saved by setAvailability, so skip it here.
	async onNotify(notification) {
		notification.accept().catch(() => {});
		const status = getDndStatus(notification.request.body);
		if (!status || this.state.availabilityPending || status === this.state.availability) return;
		this.phone.log(`DND is ${status === "Away" ? "on" : "off"} on the PBX: ${status}`);
		this.state.availability = status;
		await this.phone.api.setAvailability(status).catch((error) => this.phone.log(`Could not save ${status}: ${error.message}`));
	}
}
