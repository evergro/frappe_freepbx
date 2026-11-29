import { describe, expect, it, vi } from "vitest";
import { createState, Softphone } from "./phone";

function makePhone(classification) {
	const api = {
		startCall: vi.fn(async () => ({ name: "CALL-1", contact: null, party: null })),
		updateCall: vi.fn(async (name, status) =>
			status === "Completed" ? { status, classification, classify_as: classification ? ["Lead", "Customer", "Supplier"] : [] } : { status }
		),
		saveWrapUp: vi.fn(async () => ({})),
		disregardNumber: vi.fn(async () => ({ status: "Disregarded" })),
		classifyNumber: vi.fn(async () => ({ doctype: "Lead", name: "CRM-LEAD-1", title: "Thandi" })),
	};
	const phone = new Softphone({ api, state: createState(), notify: vi.fn() });
	phone.beginCall({ stateChange: { addListener: () => {} } }, "0825550142", "Incoming", "active");
	return { phone, api };
}

describe("classify this number (spec 010)", () => {
	it("asks after a call with a number that matched nobody", async () => {
		const { phone } = makePhone("825550142");
		phone.answered = true;
		phone.finishCall("Completed");
		await phone.callName;
		expect(phone.state.classification).toBe("825550142");
	});

	it("does not ask about a known number", async () => {
		const { phone } = makePhone(null);
		phone.answered = true;
		phone.finishCall("Completed");
		await phone.callName;
		expect(phone.state.classification).toBe("");
	});

	it("disregard tells the server and stops asking", async () => {
		const { phone, api } = makePhone("825550142");
		phone.answered = true;
		phone.finishCall("Completed");
		await phone.callName;
		await phone.disregardNumber();
		expect(api.disregardNumber).toHaveBeenCalledWith("825550142");
		expect(phone.state.classification).toBe("");
	});

	it("offers the choices the server allows", async () => {
		const { phone } = makePhone("825550142");
		phone.answered = true;
		phone.finishCall("Completed");
		await phone.callName;
		expect(phone.state.classifyAs).toEqual(["Lead", "Customer", "Supplier"]);
	});

	it("makes a Lead, or adds the number to an existing record, then stops asking", async () => {
		const { phone, api } = makePhone("825550142");
		phone.answered = true;
		phone.finishCall("Completed");
		await phone.callName;
		const result = await phone.classifyNumber("Lead", { name: "Thandi" });
		expect(api.classifyNumber).toHaveBeenCalledWith("825550142", "Lead", "Thandi", "");
		expect(result.title).toBe("Thandi");
		expect(phone.state.classification).toBe("");
	});
});
