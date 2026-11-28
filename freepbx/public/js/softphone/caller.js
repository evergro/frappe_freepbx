// Decision 9: keep the PBX caller ID prefix (for example "Sales:" from a ring group) and put
// the matched name in place of the number after it.
export function getCallerLabel(displayName, number, matchTitle) {
	const name = String(displayName || "").trim();
	const prefix = name.match(/^([^:]+:)\s*/);
	const who = matchTitle || (prefix ? name.slice(prefix[0].length) : "") || number;
	return prefix ? `${prefix[1]} ${who}` : matchTitle || name || number;
}
