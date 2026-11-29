import { describe, expect, it, vi } from "vitest";
import { createState, Softphone } from "./phone";

// The DND code call: a fake Inviter the test answers, rejects or leaves ringing.
const calls = [];
vi.mock("sip.js", async (importOriginal) => {
	const sip = await importOriginal();
	class FakeInviter {
		constructor(userAgent, target) {
			this.target = target.toString();
			this.listeners = [];
			this.stateChange = { addListener: (listener) => this.listeners.push(listener) };
			this.bye = vi.fn(async () => this.setState(sip.SessionState.Terminated));
			this.cancel = vi.fn(async () => this.setState(sip.SessionState.Terminated));
			calls.push(this);
		}
		async invite({ requestDelegate }) {
			this.requestDelegate = requestDelegate;
		}
		answerAndHangUp() {
			this.setState(sip.SessionState.Established);
			this.setState(sip.SessionState.Terminated);
		}
		reject(statusCode) {
			this.requestDelegate.onReject({ message: { statusCode } });
			this.setState(sip.SessionState.Terminated);
		}
		setState(state) {
			this.listeners.forEach((listener) => listener(state));
		}
	}
	return { ...sip, Inviter: FakeInviter };
});

vi.mock("./tones", () => ({ playKeyTone: vi.fn(), startRingback: vi.fn(), startRingtone: vi.fn(), stopTones: vi.fn(), unlockAudio: vi.fn() }));

function makePhone() {
	const api = { setAvailability: vi.fn(async (status) => ({ availability: status })) };
	const notify = vi.fn();
	const phone = new Softphone({ api, state: createState(), notify });
	phone.config = { domain: "pbx.test", dnd_on_code: "*78", dnd_off_code: "*79" };
	phone.state.registered = true;
	return { phone, api, notify };
}

async function lastCall() {
	await vi.waitFor(() => expect(calls.length).toBeGreaterThan(0));
	return calls[calls.length - 1];
}

describe("setAvailability", () => {
	it("dials the DND on code for Away and saves Away once the PBX has taken it", async () => {
		const { phone, api } = makePhone();
		calls.length = 0;
		const result = phone.setAvailability("Away");
		const call = await lastCall();
		expect(call.target).toBe("sip:*78@pbx.test");
		expect(phone.state.availabilityPending).toBe(true);
		expect(api.setAvailability).not.toHaveBeenCalled();

		call.answerAndHangUp();
		expect(await result).toBe(true);
		expect(api.setAvailability).toHaveBeenCalledWith("Away");
		expect(phone.state.availability).toBe("Away");
		expect(phone.state.availabilityPending).toBe(false);
	});

	it("dials the DND off code for Available", async () => {
		const { phone } = makePhone();
		phone.state.availability = "Away";
		calls.length = 0;
		const result = phone.setAvailability("Available");
		(await lastCall()).answerAndHangUp();
		expect(await result).toBe(true);
		expect(calls[0].target).toBe("sip:*79@pbx.test");
		expect(phone.state.availability).toBe("Available");
	});

	it("keeps the old status when the PBX refuses the code", async () => {
		const { phone, api, notify } = makePhone();
		calls.length = 0;
		const result = phone.setAvailability("Away");
		(await lastCall()).reject(404);
		expect(await result).toBe(false);
		expect(api.setAvailability).not.toHaveBeenCalled();
		expect(phone.state.availability).toBe("Available");
		expect(notify).toHaveBeenCalledWith("Could not set Away: the PBX answered 404");
	});

	it("says when the PBX never answers the code, and cancels the call", async () => {
		vi.useFakeTimers();
		try {
			const { phone, notify } = makePhone();
			calls.length = 0;
			const result = phone.setAvailability("Away");
			await vi.waitFor(() => expect(calls.length).toBe(1));
			await vi.advanceTimersByTimeAsync(15000);
			expect(await result).toBe(false);
			expect(calls[0].cancel).toHaveBeenCalled();
			expect(notify).toHaveBeenCalledWith(
				"Could not set Away: the PBX did not answer *78 within 15 seconds. Check that the Do Not Disturb module is enabled on the PBX",
			);
		} finally {
			vi.useRealTimers();
		}
	});

	it("does nothing during a call or when not connected", async () => {
		const { phone, notify } = makePhone();
		calls.length = 0;
		phone.session = {};
		expect(await phone.setAvailability("Away")).toBe(false);
		expect(notify).toHaveBeenLastCalledWith("Finish the call first.");
		phone.session = null;
		phone.state.registered = false;
		expect(await phone.setAvailability("Away")).toBe(false);
		expect(notify).toHaveBeenLastCalledWith("The phone is not connected yet.");
		expect(calls).toHaveLength(0);
	});

	it("does not dial again for the status the user already has, unless forced", async () => {
		const { phone } = makePhone();
		calls.length = 0;
		expect(await phone.setAvailability("Available")).toBe(false);
		expect(calls).toHaveLength(0);
		const result = phone.setAvailability("Available", { force: true });
		(await lastCall()).answerAndHangUp();
		expect(await result).toBe(true);
		expect(calls[0].target).toBe("sip:*79@pbx.test");
	});
});
