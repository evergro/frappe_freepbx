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

// Calls a feature code such as *78. The PBX answers, sets DND after a second, plays its
// message and hangs up, so the call counts only once the PBX has ended it after answering.
// Never a call on the card and never logged (feature-code calls are not logged).
export function dialFeatureCode(userAgent, uri, sessionOptions) {
	const inviter = new Inviter(userAgent, uri, sessionOptions);
	const code = uri.user;
	return new Promise((resolve, reject) => {
		let answered = false;
		let timedOut = false;
		let failureCode = null;
		const answerTimer = setTimeout(() => {
			timedOut = true;
			inviter.cancel().catch(() => {});
		}, ANSWER_TIMEOUT_MS);
		let hangUpTimer = null;
		inviter.stateChange.addListener((sessionState) => {
			console.log(`FreePBX: ${code} call ${sessionState}`);
			if (sessionState === SessionState.Established) {
				answered = true;
				clearTimeout(answerTimer);
				hangUpTimer = setTimeout(() => inviter.bye().catch(() => {}), HANG_UP_AFTER_MS);
			} else if (sessionState === SessionState.Terminated) {
				clearTimeout(answerTimer);
				clearTimeout(hangUpTimer);
				if (answered) resolve();
				else reject(new Error(getFailure(code, { timedOut, failureCode })));
			}
		});
		const requestDelegate = {
			onProgress: (response) => console.log(`FreePBX: ${code} call got ${response.message.statusCode}`),
			onReject: (response) => {
				failureCode ??= response.message.statusCode;
				console.log(`FreePBX: ${code} call got ${failureCode}`);
			},
		};
		inviter.invite({ requestDelegate }).catch((error) => {
			clearTimeout(answerTimer);
			reject(error);
		});
	});
}

// Says which way the code call failed, so a PBX that routes the code nowhere is easy to spot.
function getFailure(code, { timedOut, failureCode }) {
	if (timedOut) return `the PBX did not answer ${code} within ${ANSWER_TIMEOUT_MS / 1000} seconds. Check that the Do Not Disturb module is enabled on the PBX`;
	if (failureCode) return `the PBX answered ${failureCode}`;
	return `the PBX ended the ${code} call without answering`;
}
