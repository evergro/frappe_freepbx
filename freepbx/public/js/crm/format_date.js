// A recent call's time on /crm, which has no frappe.datetime. The server sends "YYYY-MM-DD
// HH:mm:ss" in the system time zone; it is read and shown as is, so no zone is converted.
export function formatCallDate(value, now = new Date()) {
	const match = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/.exec(value || "");
	if (!match) return "";
	const [, year, month, day, hour, minute] = match.map(Number);
	const date = new Date(year, month - 1, day, hour, minute);
	const time = date.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
	if (date.toDateString() === now.toDateString()) return time;
	const sameYear = year === now.getFullYear();
	const dayText = date.toLocaleDateString(undefined, { day: "numeric", month: "short", ...(sameYear ? {} : { year: "numeric" }) });
	return `${dayText}, ${time}`;
}
