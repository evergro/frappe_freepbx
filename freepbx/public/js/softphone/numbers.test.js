import { describe, expect, it } from "vitest";
import { isDialable, toDialString } from "./numbers";

const SOUTH_AFRICA = { country_code: "27", national_prefix: "0", international_prefix: "00" };

describe("toDialString", () => {
	it("dials a local number for a +27 number", () => {
		expect(toDialString("+27 82 555 0142", SOUTH_AFRICA)).toBe("0825550142");
	});

	it("adds the international prefix for another country", () => {
		expect(toDialString("+44 20 7946 0958", SOUTH_AFRICA)).toBe("00442079460958");
	});

	it("keeps a national number and an extension as they are", () => {
		expect(toDialString("082-555 (0142)", SOUTH_AFRICA)).toBe("0825550142");
		expect(toDialString("302", SOUTH_AFRICA)).toBe("302");
	});
});

describe("isDialable", () => {
	it("allows digits, star and hash only", () => {
		expect(isDialable("*76")).toBe(true);
		expect(isDialable("082abc")).toBe(false);
		expect(isDialable("")).toBe(false);
	});
});
