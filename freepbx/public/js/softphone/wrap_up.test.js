import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createState, Softphone } from "./phone";

function makePhone() {
	const api = {
		startCall: vi.fn(async () => ({ name: "CALL-1", contact: null, party: null })),
		updateCall: vi.fn(async () => ({})),
		saveWrapUp: vi.fn(async () => ({})),
	};
	const notify = vi.fn();
	const phone = new Softphone({ api, state: createState(), notify });
	const session = { stateChange: { addListener: () => {} } };
	phone.beginCall(session, "0825550142", "Outgoing", "active");
	return { phone, api, notify };
}

describe("wrap-up", () => {
	beforeEach(() => vi.useFakeTimers());
	afterEach(() => vi.useRealTimers());

	it("shows the after-call screen only for an answered call", async () => {
		const { phone } = makePhone();
		phone.answered = true;
		phone.finishCall("Completed");
		expect(phone.state.phase).toBe("wrap");
		await vi.advanceTimersByTimeAsync(10000);
		expect(phone.state.phase).toBe("wrap");

		const missed = makePhone().phone;
		missed.finishCall("No Answer");
		await vi.advanceTimersByTimeAsync(3000);
		expect(missed.state.phase).toBe("idle");
	});

	it("saves notes a moment after the user stops typing", async () => {
		const { phone, api } = makePhone();
		phone.setNotes("Wants");
		phone.setNotes("Wants a quote");
		await vi.advanceTimersByTimeAsync(2000);
		expect(api.saveWrapUp).toHaveBeenCalledTimes(1);
		expect(api.saveWrapUp).toHaveBeenCalledWith("CALL-1", "Wants a quote", "");
	});

	it("saves the outcome and notes, then closes", async () => {
		const { phone, api } = makePhone();
		phone.answered = true;
		phone.finishCall("Completed");
		Object.assign(phone.state, { notes: "Thursday 9:00", outcome: "Schedule confirmed" });
		await phone.saveAndClose();
		expect(api.saveWrapUp).toHaveBeenCalledWith("CALL-1", "Thursday 9:00", "Schedule confirmed");
		expect(phone.state.phase).toBe("idle");
	});

	it("stays open and says so when saving fails", async () => {
		const { phone, api, notify } = makePhone();
		phone.answered = true;
		phone.finishCall("Completed");
		api.saveWrapUp.mockRejectedValueOnce(new Error("Not permitted"));
		await phone.saveAndClose();
		expect(phone.state.phase).toBe("wrap");
		expect(notify).toHaveBeenCalledWith("Could not save the call: Not permitted");
	});

	it("keeps unsaved notes when the card is closed without saving", async () => {
		const { phone, api } = makePhone();
		phone.answered = true;
		phone.finishCall("Completed");
		phone.setNotes("Call back next week");
		phone.close();
		await vi.runAllTimersAsync();
		expect(api.saveWrapUp).toHaveBeenCalledWith("CALL-1", "Call back next week", "");
		expect(api.saveWrapUp).toHaveBeenCalledTimes(1);
	});
});

describe("add task", () => {
	it("adds the task to the call once its record exists", async () => {
		const { phone, api } = makePhone();
		api.addTask = vi.fn(async () => ({ name: "TODO-1", reference_title: "Thabo Nkosi" }));
		const result = await phone.addTask("Send the quote", "2026-12-01");
		expect(api.addTask).toHaveBeenCalledWith("CALL-1", "Send the quote", "2026-12-01");
		expect(result.reference_title).toBe("Thabo Nkosi");
	});

	it("refuses when the call record could not be saved", async () => {
		const { phone, api } = makePhone();
		phone.callName = Promise.resolve(null);
		api.addTask = vi.fn();
		await expect(phone.addTask("Send the quote")).rejects.toThrow("The call was not saved");
		expect(api.addTask).not.toHaveBeenCalled();
	});
});
