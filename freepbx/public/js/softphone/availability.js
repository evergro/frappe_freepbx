// Available and Away (spec 006). Away is FreePBX Do Not Disturb, turned on and off by calling
// its feature codes, so the desk phone on the same extension stops ringing too.
import { Inviter, SessionState } from "sip.js";

const ANSWER_TIMEOUT_MS = 15000;
const HANG_UP_AFTER_MS = 10000;

// The navbar dot: green when registered and Available, amber when Away, grey when this tab's
// phone is not connected. Another tab holding the phone counts as not connected here.
export function getPhoneDot({ registered, otherTab, availability }) {
	if (!registered || otherTab) return "grey";
	return availability === "Away" ? "amber" : "green";
}

// Calls a feature code such as *76. The PBX answers, sets DND after a second, plays its
// message and hangs up, so the call counts only once the PBX has ended it after answering.
// Never a call on the card and never logged (feature-code calls are not logged).
export function dialFeatureCode(userAgent, uri, sessionOptions) {
	const inviter = new Inviter(userAgent, uri, sessionOptions);
	return new Promise((resolve, reject) => {
		let answered = false;
		let failureCode = null;
		const answerTimer = setTimeout(() => inviter.cancel().catch(() => {}), ANSWER_TIMEOUT_MS);
		let hangUpTimer = null;
		inviter.stateChange.addListener((sessionState) => {
			if (sessionState === SessionState.Established) {
				answered = true;
				clearTimeout(answerTimer);
				hangUpTimer = setTimeout(() => inviter.bye().catch(() => {}), HANG_UP_AFTER_MS);
			} else if (sessionState === SessionState.Terminated) {
				clearTimeout(answerTimer);
				clearTimeout(hangUpTimer);
				if (answered) resolve();
				else reject(new Error(failureCode ? `the PBX answered ${failureCode}` : "the PBX did not answer"));
			}
		});
		const requestDelegate = { onReject: (response) => (failureCode = response.message.statusCode) };
		inviter.invite({ requestDelegate }).catch((error) => {
			clearTimeout(answerTimer);
			reject(error);
		});
	});
}
