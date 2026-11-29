import { describe, expect, it } from "vitest";
import { getPhoneDot } from "./availability";

describe("getPhoneDot", () => {
	it("is green when registered and Available", () => {
		expect(getPhoneDot({ registered: true, availability: "Available" })).toBe("green");
	});

	it("is amber when registered and Away", () => {
		expect(getPhoneDot({ registered: true, availability: "Away" })).toBe("amber");
	});

	it("is grey when not registered, even when Away", () => {
		expect(getPhoneDot({ registered: false, availability: "Away" })).toBe("grey");
	});

	it("is grey when another tab holds the phone", () => {
		expect(getPhoneDot({ registered: true, otherTab: true, availability: "Available" })).toBe("grey");
	});
});
