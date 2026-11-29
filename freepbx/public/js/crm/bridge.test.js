import { describe, expect, it, vi } from "vitest";
import { connectCallButtons, findCallStore } from "./bridge";

// Behaves like CRM's `crm-global` Pinia store: `makeCall` runs what `setMakeCall` set last, and
// `$onAction` listeners can run code after an action.
function makeStore() {
	let target = () => {};
	const listeners = [];
	const store = {
		makeCall: (number) => target(number),
		setMakeCall(method) {
			const afters = [];
			listeners.forEach((listener) => listener({ name: "setMakeCall", args: [method], after: (callback) => afters.push(callback) }));
			target = method;
			afters.forEach((callback) => callback());
		},
		$onAction: (listener) => listeners.push(listener),
	};
	return store;
}

const appWith = (stores) => ({ config: { globalProperties: { $pinia: { _s: new Map(Object.entries(stores)) } } } });

describe("CRM call buttons", () => {
	it("reach our phone", () => {
		const store = makeStore();
		const ours = vi.fn();
		connectCallButtons(store, ours);
		store.makeCall("0825550142");
		expect(ours).toHaveBeenCalledWith("0825550142");
	});

	it("stay with our phone when CRM's CallUI sets its own router", () => {
		const store = makeStore();
		const ours = vi.fn();
		const twilio = vi.fn();
		connectCallButtons(store, ours);
		store.setMakeCall(twilio);
		store.makeCall("0825550142");
		expect(ours).toHaveBeenCalledWith("0825550142");
		expect(twilio).not.toHaveBeenCalled();
	});

	it("finds CRM's store, and nothing when a CRM upgrade renames it", () => {
		const store = makeStore();
		expect(findCallStore(appWith({ "crm-global": store }))).toBe(store);
		expect(findCallStore(appWith({ "crm-calls": store }))).toBeNull();
		expect(findCallStore(appWith({ "crm-global": { makeCall: () => {} } }))).toBeNull();
	});
});
