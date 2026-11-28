// Blind and attended transfer (spec 005) of the call the phone is on. Kept apart from phone.js
// so the call itself and passing it on can be read one at a time.
import { Inviter, SessionState, UserAgent } from "sip.js";
import { isDialable, toDialString } from "./numbers";

export class Transfer {
	constructor(phone) {
		this.phone = phone;
		this.consultation = null;
	}

	get state() {
		return this.phone.state;
	}

	get canTransfer() {
		return this.phone.session?.state === SessionState.Established && !this.state.transferring && !this.consultation;
	}

	getTargetUri(number) {
		const dial = toDialString(number, this.phone.config);
		return isDialable(dial) ? UserAgent.makeURI(`sip:${dial}@${this.phone.config.domain}`) : null;
	}

	// Blind (decision 1): a REFER sends the caller to the target and we drop off.
	async blind(number, label) {
		const uri = this.getTargetUri(number);
		if (!this.canTransfer || !uri) return;
		await this.refer(uri, label || number);
	}

	// Attended (decision 2), first step: hold the caller and call the colleague on a second session.
	async consult(number, label) {
		const uri = this.getTargetUri(number);
		if (!this.canTransfer || !uri) return;
		if (!this.state.held) await this.phone.toggleHold();
		if (!this.state.held) return;

		const consultation = new Inviter(this.phone.userAgent, uri, this.phone.getSessionOptions());
		this.consultation = consultation;
		this.state.consult = { target: label || number, connected: false };
		consultation.stateChange.addListener((sessionState) => this.onConsultationState(consultation, sessionState));
		try {
			await consultation.invite();
		} catch (error) {
			this.phone.notify(`Could not call ${label || number}: ${error.message}`);
			this.endConsultation(consultation);
		}
	}

	onConsultationState(consultation, sessionState) {
		if (consultation !== this.consultation) return;
		if (sessionState === SessionState.Established) {
			this.state.consult.connected = true;
			this.phone.attachRemoteAudio(consultation);
		} else if (sessionState === SessionState.Terminated) {
			const { target, connected } = this.state.consult;
			if (!connected) this.phone.notify(`${target} did not answer. The caller is still on hold.`);
			this.endConsultation(consultation);
		}
	}

	// Attended, last step: REFER the caller with Replaces, so the PBX joins them to the colleague.
	async complete() {
		const consultation = this.consultation;
		if (consultation?.state !== SessionState.Established || this.state.transferring) return;
		await this.refer(consultation, this.state.consult.target);
	}

	// Back to caller: the colleague's call ends and the caller stays on hold until Resume.
	back() {
		const consultation = this.consultation;
		if (!consultation) return;
		this.endConsultation(consultation);
		hangUpSession(consultation);
	}

	// The main call ended (or was transferred): end any call to a colleague with it.
	finish() {
		if (this.consultation) this.back();
	}

	endConsultation(consultation) {
		if (consultation !== this.consultation) return;
		this.consultation = null;
		this.state.consult = null;
		if (this.phone.session) this.phone.attachRemoteAudio(this.phone.session);
	}

	async refer(referTo, target) {
		const session = this.phone.session;
		this.state.transferring = target;
		try {
			await new Promise((resolve, reject) => {
				const onReject = (response) => reject(new Error(response.message.reasonPhrase));
				const onNotify = (notification) => this.onNotify(session, notification, target);
				session.refer(referTo, { requestDelegate: { onAccept: resolve, onReject }, onNotify }).catch(reject);
			});
		} catch (error) {
			if (session === this.phone.session) this.state.transferring = "";
			this.phone.notify(`Could not transfer the call: ${error.message}`);
		}
	}

	// The PBX reports the transfer in NOTIFYs. It normally ends our leg itself on success (decision 7).
	onNotify(session, notification, target) {
		notification.accept().catch(() => {});
		const code = Number(/^SIP\/2\.0 (\d{3})/.exec(notification.request.body || "")?.[1]);
		if (code >= 200 && code < 300) {
			this.addNote(target);
			if (session.state === SessionState.Established) session.bye().catch(() => {});
		} else if (code >= 300) {
			if (session === this.phone.session) this.state.transferring = "";
			this.phone.notify(`The transfer did not go through (${code}). The caller is still with you.`);
		}
	}

	// The call history says where the call went (decision 6), in notes the user can still edit.
	addNote(target) {
		const line = `Transferred to ${target}.`;
		this.phone.setNotes(this.state.notes ? `${this.state.notes}\n${line}` : line);
	}
}

function hangUpSession(session) {
	if (session.state === SessionState.Established) session.bye().catch(() => {});
	else if (session.state !== SessionState.Terminated) session.cancel().catch(() => {});
}
