import { describe, expect, it } from "vitest";
import { formatCallDate } from "./format_date";

const now = new Date(2026, 10, 29, 12, 0);
const time = (hour, minute) => new Date(2026, 0, 1, hour, minute).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });

describe("formatCallDate", () => {
	it("shows only the time for a call today", () => {
		expect(formatCallDate("2026-11-29 09:14:21.298642", now)).toBe(time(9, 14));
	});

	it("adds the day for an older call", () => {
		expect(formatCallDate("2026-11-27 16:05:00", now)).toContain(time(16, 5));
		expect(formatCallDate("2026-11-27 16:05:00", now)).toContain("27");
	});

	it("adds the year for a call in another year", () => {
		expect(formatCallDate("2025-12-31 08:00:00", now)).toContain("2025");
	});

	it("is empty without a date", () => {
		expect(formatCallDate(null, now)).toBe("");
		expect(formatCallDate("not a date", now)).toBe("");
	});
});
