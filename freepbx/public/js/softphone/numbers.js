// Dialing rules come from FreePBX Settings: +27821234567 dials 0821234567, +4420... dials 004420...
export function toDialString(number, rules = {}) {
	let dial = String(number || "").replace(/[\s\-().]/g, "");
	if (!dial.startsWith("+")) return dial;

	dial = dial.slice(1);
	const countryCode = rules.country_code || "";
	if (countryCode && dial.startsWith(countryCode)) {
		return (rules.national_prefix || "") + dial.slice(countryCode.length);
	}
	return (rules.international_prefix || "") + dial;
}

export function isDialable(dial) {
	return /^[0-9*#]+$/.test(dial);
}
