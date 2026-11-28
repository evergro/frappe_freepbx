import { describe, expect, it } from "vitest";
import { advanceStatus, getOutcome } from "./status";

describe("advanceStatus", () => {
	it("moves forward", () => {
		expect(advanceStatus("", "Queued")).toBe("Queued");
		expect(advanceStatus("Queued", "Ringing")).toBe("Ringing");
		expect(advanceStatus("Ringing", "In Progress")).toBe("In Progress");
		expect(advanceStatus("In Progress", "Completed")).toBe("Completed");
	});

	it("never goes back from Completed", () => {
		expect(advanceStatus("Completed", "Ringing")).toBe("Completed");
		expect(advanceStatus("Completed", "Failed")).toBe("Completed");
	});

	it("ignores a late Ringing and an unknown status", () => {
		expect(advanceStatus("In Progress", "Ringing")).toBe("In Progress");
		expect(advanceStatus("Ringing", "Sideways")).toBe("Ringing");
	});
});

describe("getOutcome", () => {
	it("maps how the call ended to a status", () => {
		expect(getOutcome({ answered: true })).toBe("Completed");
		expect(getOutcome({ endedByUs: true })).toBe("Canceled");
		expect(getOutcome({ direction: "Incoming" })).toBe("No Answer");
		expect(getOutcome({ direction: "Outgoing", failureCode: 486 })).toBe("Busy");
		expect(getOutcome({ direction: "Outgoing", failureCode: 480 })).toBe("No Answer");
		expect(getOutcome({ direction: "Outgoing", failureCode: 503 })).toBe("Failed");
	});
});
