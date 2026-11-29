import { describe, expect, it } from "vitest";
import { getErrorMessage } from "./request";

describe("getErrorMessage", () => {
	it("uses Frappe's own message without its HTML", () => {
		const data = { _server_messages: JSON.stringify([JSON.stringify({ message: "Not <b>permitted</b>" })]) };
		expect(getErrorMessage(data)).toBe("Not permitted");
	});

	it("falls back to the exception line without its class name", () => {
		expect(getErrorMessage({ exception: "frappe.exceptions.ValidationError: Invalid call direction" })).toBe("Invalid call direction");
	});

	it("is empty when the server said nothing", () => {
		expect(getErrorMessage({})).toBe("");
	});
});
