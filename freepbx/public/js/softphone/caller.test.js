import { describe, expect, it } from "vitest";
import { getCallerLabel } from "./caller";

describe("getCallerLabel", () => {
	it("keeps the ring group prefix and puts the matched name after it", () => {
		expect(getCallerLabel("Sales: 0825550142", "0825550142", "Thabo Nkosi")).toBe("Sales: Thabo Nkosi");
	});

	it("keeps the PBX text after the prefix when nobody matched", () => {
		expect(getCallerLabel("Sales: 0825550142", "0825550142", null)).toBe("Sales: 0825550142");
	});

	it("uses the matched name, then the caller ID name, then the number", () => {
		expect(getCallerLabel("THABO N", "0825550142", "Thabo Nkosi")).toBe("Thabo Nkosi");
		expect(getCallerLabel("THABO N", "0825550142", null)).toBe("THABO N");
		expect(getCallerLabel("", "0825550142", null)).toBe("0825550142");
	});
});
