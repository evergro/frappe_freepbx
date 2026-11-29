import { describe, expect, it, vi } from "vitest";
import { SessionState } from "sip.js";
import { createState, Softphone } from "./phone";

// The colleague's leg in an attended transfer: a fake Inviter the test moves through its states.
const consultations = [];
vi.mock("sip.js", async (importOriginal) => {
	const sip = await importOriginal();
	class FakeInviter {
		constructor(userAgent, target) {
			this.target = target.toString();
			this.state = sip.SessionState.Initial;
			this.listeners = [];
			this.stateChange = { addListener: (listener) => this.listeners.push(listener) };
			this.bye = vi.fn(async () => this.setState(sip.SessionState.Terminated));
			this.cancel = vi.fn(async () => this.setState(sip.SessionState.Terminated));
			consultations.push(this);
		}
		async invite() {
			this.setState(sip.SessionState.Establishing);
		}
		setState(state) {
			this.state = state;
			this.listeners.forEach((listener) => listener(state));
		}
	}
	return { ...sip, Inviter: FakeInviter };
});

vi.mock("./tones", () => ({ playKeyTone: vi.fn(), startRingback: vi.fn(), startRingtone: vi.fn(), stopTones: vi.fn(), unlockAudio: vi.fn() }));

function makeNotify(body) {
	return { accept: vi.fn(async () => {}), request: { body } };
}

function makePhone({ accept = true } = {}) {
	const session = {
		state: SessionState.Established,
		sessionDescriptionHandlerOptionsReInvite: {},
		invite: vi.fn(async ({ requestDelegate }) => requestDelegate.onAccept()),
		bye: vi.fn(async () => {}),
		refer: vi.fn(async (target, { requestDelegate, onNotify }) => {
			session.referTo = target.toString();
			session.onNotify = onNotify;
			if (accept) requestDelegate.onAccept();
			else requestDelegate.onReject({ message: { reasonPhrase: "Forbidden" } });
		}),
	};
	const api = { saveWrapUp: vi.fn(async () => ({})), updateCall: vi.fn(async () => ({})) };
	const notify = vi.fn();
	const phone = new Softphone({ api, state: createState(), notify });
	phone.config = { domain: "pbx.test", country_code: "27", national_prefix: "0", international_prefix: "00" };
	Object.assign(phone, { session, callName: Promise.resolve("CALL-1") });
	phone.state.status = "In Progress";
	return { phone, session, notify };
}

describe("blind transfer", () => {
	it("refers the caller to the target and hangs up when the PBX reports success", async () => {
		const { phone, session } = makePhone();
		await phone.transfers.blind("302", "Maria");
		expect(session.referTo).toBe("sip:302@pbx.test");
		expect(phone.state.transferring).toBe("Maria");
		session.onNotify(makeNotify("SIP/2.0 100 Trying"));
		expect(session.bye).not.toHaveBeenCalled();
		session.onNotify(makeNotify("SIP/2.0 200 OK"));
		expect(session.bye).toHaveBeenCalled();
		expect(phone.state.notes).toBe("Transferred to Maria.");
	});

	it("keeps the caller and says so when the PBX refuses the REFER", async () => {
		const { phone, notify } = makePhone({ accept: false });
		await phone.transfers.blind("302", "Maria");
		expect(phone.state.transferring).toBe("");
		expect(notify).toHaveBeenCalledWith("Could not transfer the call: Forbidden");
	});

	it("keeps the caller when the target fails after the REFER was accepted", async () => {
		const { phone, session, notify } = makePhone();
		await phone.transfers.blind("302", "Maria");
		session.onNotify(makeNotify("SIP/2.0 486 Busy Here"));
		expect(session.bye).not.toHaveBeenCalled();
		expect(phone.state.transferring).toBe("");
		expect(notify).toHaveBeenCalledWith("The transfer did not go through (486). The caller is still with you.");
	});

	it("adds the transfer to notes already typed", async () => {
		const { phone, session } = makePhone();
		phone.state.notes = "Wants a quote";
		await phone.transfers.blind("600", "Sales queue");
		session.onNotify(makeNotify("SIP/2.0 200 OK"));
		expect(phone.state.notes).toBe("Wants a quote\nTransferred to Sales queue.");
	});
});

describe("attended transfer", () => {
	async function consult() {
		const made = makePhone();
		made.phone.attachRemoteAudio = vi.fn();
		await made.phone.transfers.consult("302", "Maria");
		return { ...made, consultation: consultations.at(-1) };
	}

	it("holds the caller and calls the colleague", async () => {
		const { phone, consultation } = await consult();
		expect(phone.state.held).toBe(true);
		expect(consultation.target).toBe("sip:302@pbx.test");
		expect(phone.state.consult).toEqual({ target: "Maria", connected: false });
		consultation.setState(SessionState.Established);
		expect(phone.state.consult.connected).toBe(true);
	});

	it("Back to caller ends the colleague's call and returns with the caller still held", async () => {
		const { phone, consultation } = await consult();
		consultation.setState(SessionState.Established);
		phone.transfers.back();
		expect(consultation.bye).toHaveBeenCalled();
		expect([phone.state.consult, phone.state.held, phone.state.status]).toEqual([null, true, "In Progress"]);
		expect(phone.transfers.canTransfer).toBe(true);
	});

	it("Complete transfer refers the caller to the colleague's call", async () => {
		const { phone, session, consultation } = await consult();
		consultation.setState(SessionState.Established);
		await phone.transfers.complete();
		expect(session.refer.mock.calls[0][0]).toBe(consultation);
		session.onNotify(makeNotify("SIP/2.0 200 OK"));
		expect(session.bye).toHaveBeenCalled();
		expect(phone.state.notes).toBe("Transferred to Maria.");
	});

	it("says so when the colleague does not answer, and keeps the caller on hold", async () => {
		const { phone, consultation, notify } = await consult();
		consultation.setState(SessionState.Terminated);
		expect(notify).toHaveBeenCalledWith("Maria did not answer. The caller is still on hold.");
		expect([phone.state.consult, phone.state.held]).toEqual([null, true]);
	});

	it("ends the colleague's call when the caller hangs up", async () => {
		const { phone, consultation } = await consult();
		phone.answered = true;
		phone.finishCall("Completed");
		expect(consultation.cancel).toHaveBeenCalled();
		expect(phone.state.consult).toBe(null);
	});
});
