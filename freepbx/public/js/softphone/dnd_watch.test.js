import { describe, expect, it, vi } from "vitest";
import { createState, Softphone } from "./phone";
import { getDndStatus } from "./dnd_watch";

const subscribers = [];
vi.mock("sip.js", async (importOriginal) => {
	const sip = await importOriginal();
	class FakeSubscriber {
		constructor(userAgent, target, event, options) {
			Object.assign(this, { target: target.toString(), event, options, state: sip.SubscriptionState.Initial });
			this.subscribe = vi.fn(async () => (this.state = sip.SubscriptionState.Subscribed));
			this.unsubscribe = vi.fn(async () => (this.state = sip.SubscriptionState.Terminated));
			subscribers.push(this);
		}
	}
	return { ...sip, Subscriber: FakeSubscriber };
});

vi.mock("./tones", () => ({ playKeyTone: vi.fn(), startRingback: vi.fn(), startRingtone: vi.fn(), stopTones: vi.fn(), unlockAudio: vi.fn() }));

// What Asterisk sends for Custom:DEVDND305: busy (DND on) is a confirmed dialog.
const DND_ON = `<?xml version="1.0"?><dialog-info xmlns="urn:ietf:params:xml:ns:dialog-info" version="1" state="full" entity="sip:*76305@pbx.test"><dialog id="*76305"><state>confirmed</state></dialog></dialog-info>`;
const DND_OFF = `<?xml version="1.0"?><dialog-info xmlns="urn:ietf:params:xml:ns:dialog-info" version="2" state="full" entity="sip:*76305@pbx.test"></dialog-info>`;
const DND_OFF_TERMINATED = DND_OFF.replace("></dialog-info>", '><dialog id="*76305"><state>terminated</state></dialog></dialog-info>');

function makePhone() {
	const api = { setAvailability: vi.fn(async (status) => ({ availability: status })) };
	const phone = new Softphone({ api, state: createState() });
	phone.config = { domain: "pbx.test", extension: "305", dnd_toggle_code: "*76" };
	subscribers.length = 0;
	phone.dndWatch.start();
	return { phone, api, subscriber: subscribers[0] };
}

function notify(phone, body) {
	const notification = { request: { body }, accept: vi.fn(async () => {}) };
	return phone.dndWatch.onNotify(notification).then(() => notification);
}

describe("getDndStatus", () => {
	it("reads a confirmed dialog as Away and anything else as Available", () => {
		expect(getDndStatus(DND_ON)).toBe("Away");
		expect(getDndStatus(DND_OFF)).toBe("Available");
		expect(getDndStatus(DND_OFF_TERMINATED)).toBe("Available");
		expect(getDndStatus("")).toBe(null);
	});
});

describe("DndWatch", () => {
	it("subscribes to the extension's DND hint for dialog events", () => {
		const { subscriber } = makePhone();
		expect(subscriber.target).toBe("sip:*76305@pbx.test");
		expect(subscriber.event).toBe("dialog");
		expect(subscriber.options.extraHeaders).toContain("Accept: application/dialog-info+xml");
		expect(subscriber.subscribe).toHaveBeenCalled();
	});

	it("sets Away when DND is turned on outside Frappe, and Available when it is turned off", async () => {
		const { phone, api } = makePhone();
		const notification = await notify(phone, DND_ON);
		expect(notification.accept).toHaveBeenCalled();
		expect(phone.state.availability).toBe("Away");
		expect(api.setAvailability).toHaveBeenLastCalledWith("Away");

		await notify(phone, DND_OFF);
		expect(phone.state.availability).toBe("Available");
		expect(api.setAvailability).toHaveBeenLastCalledWith("Available");
	});

	it("saves nothing when the status did not change or the panel is already changing it", async () => {
		const { phone, api } = makePhone();
		await notify(phone, DND_OFF);
		phone.state.availabilityPending = true;
		await notify(phone, DND_ON);
		expect(api.setAvailability).not.toHaveBeenCalled();
		expect(phone.state.availability).toBe("Available");
	});

	it("subscribes once while the subscription lives, and again after it ended", async () => {
		const { phone, subscriber } = makePhone();
		phone.dndWatch.start();
		expect(subscribers).toHaveLength(1);
		phone.dndWatch.stop();
		expect(subscriber.unsubscribe).toHaveBeenCalled();
		phone.dndWatch.start();
		expect(subscribers).toHaveLength(2);
	});
});
