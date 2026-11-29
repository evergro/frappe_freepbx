// The navbar dot (spec 006): green when registered and Available, amber when Away, grey when
// this tab's phone is not connected. Another tab holding the phone counts as not connected here.
export function getPhoneDot({ registered, otherTab, availability }) {
	if (!registered || otherTab) return "grey";
	return availability === "Away" ? "amber" : "green";
}
