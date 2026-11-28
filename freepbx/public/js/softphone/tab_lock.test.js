import { afterEach, describe, expect, it, vi } from "vitest";
import { TabLock } from "./tab_lock";

function makeStorage() {
	const items = new Map();
	return {
		getItem: (key) => items.get(key) ?? null,
		setItem: (key, value) => items.set(key, value),
		removeItem: (key) => items.delete(key),
	};
}

const event = { key: "freepbx-phone-tab" };

describe("TabLock", () => {
	afterEach(() => vi.useRealTimers());

	it("lets only the first tab hold the phone", () => {
		vi.useFakeTimers();
		const storage = makeStorage();
		const first = new TabLock({ storage, tabId: "a" });
		const second = new TabLock({ storage, tabId: "b" });
		expect(first.tryAcquire()).toBe(true);
		expect(second.tryAcquire()).toBe(false);
	});

	it("tells the old tab it lost the phone when another tab uses it here", () => {
		vi.useFakeTimers();
		const storage = makeStorage();
		const first = new TabLock({ storage, tabId: "a" });
		const second = new TabLock({ storage, tabId: "b" });
		first.tryAcquire();
		second.take();
		expect(first.getChange(event)).toBe("lost");
		expect(first.held).toBe(false);
	});

	it("frees the phone when the holder closes, so another tab can take it", () => {
		vi.useFakeTimers();
		const storage = makeStorage();
		const first = new TabLock({ storage, tabId: "a" });
		const second = new TabLock({ storage, tabId: "b" });
		first.tryAcquire();
		first.release();
		expect(second.getChange(event)).toBe("free");
		expect(second.tryAcquire()).toBe(true);
	});

	it("takes over a lock with no heartbeat for 75 seconds", () => {
		vi.useFakeTimers();
		const storage = makeStorage();
		let time = 0;
		const now = () => time;
		new TabLock({ storage, now, tabId: "a" }).beat();
		const second = new TabLock({ storage, now, tabId: "b" });
		time = 60000;
		expect(second.tryAcquire()).toBe(false);
		time = 76000;
		expect(second.tryAcquire()).toBe(true);
	});
});
