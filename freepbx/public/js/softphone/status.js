// Mirrors freepbx.services.call_log.STATUS_RANK: a call record only moves forward.
export const STATUS_RANK = {
	Initiated: 0,
	Queued: 0,
	Ringing: 1,
	"In Progress": 2,
	Completed: 3,
	Failed: 3,
	Busy: 3,
	"No Answer": 3,
	Canceled: 3,
};

export const ENDED_LABELS = {
	Completed: "Call ended",
	Canceled: "Canceled",
	"No Answer": "No answer",
	Busy: "Busy",
	Failed: "Failed",
};

export function isFinal(status) {
	return STATUS_RANK[status] === 3;
}

export function advanceStatus(current, next) {
	if (!(next in STATUS_RANK) || isFinal(current)) return current;
	return STATUS_RANK[next] > (STATUS_RANK[current] ?? -1) ? next : current;
}

// The final status of a call, from how the SIP session ended.
export function getOutcome({ answered, endedByUs, direction, failureCode }) {
	if (answered) return "Completed";
	if (endedByUs) return "Canceled";
	if (direction === "Incoming") return "No Answer";
	if ([486, 600].includes(failureCode)) return "Busy";
	if ([408, 480, 487].includes(failureCode)) return "No Answer";
	return "Failed";
}
