import { describe, expect, it, vi } from "vitest";
import { SessionState } from "sip.js";
import { createState, Softphone } from "./phone";

vi.mock("./tones", () => ({ playKeyTone: vi.fn(), startRingback: vi.fn(), startRingtone: vi.fn(), stopTones: vi.fn(), unlockAudio: vi.fn() }));

function makeNotify(body) {
	return { accept: vi.fn(async () => {}), request: { body } };
}

function makePhone({ accept = true } = {}) {
	const session = {
		state: SessionState.Established,
		bye: vi.fn(async () => {}),
		refer: vi.fn(async (target, { requestDelegate, onNotify }) => {
			session.referTo = target.toString();
			session.onNotify = onNotify;
			if (accept) requestDelegate.onAccept();
			else requestDelegate.onReject({ message: { reasonPhrase: "Forbidden" } });
		}),
	};
	const api = { saveWrapUp: vi.fn(async () => ({})) };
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
		await phone.transfer("302", "Maria");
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
		await phone.transfer("302", "Maria");
		expect(phone.state.transferring).toBe("");
		expect(notify).toHaveBeenCalledWith("Could not transfer the call: Forbidden");
	});

	it("keeps the caller when the target fails after the REFER was accepted", async () => {
		const { phone, session, notify } = makePhone();
		await phone.transfer("302", "Maria");
		session.onNotify(makeNotify("SIP/2.0 486 Busy Here"));
		expect(session.bye).not.toHaveBeenCalled();
		expect(phone.state.transferring).toBe("");
		expect(notify).toHaveBeenCalledWith("The transfer did not go through (486). The caller is still with you.");
	});

	it("adds the transfer to notes already typed", async () => {
		const { phone, session } = makePhone();
		phone.state.notes = "Wants a quote";
		await phone.transfer("600", "Sales queue");
		session.onNotify(makeNotify("SIP/2.0 200 OK"));
		expect(phone.state.notes).toBe("Wants a quote\nTransferred to Sales queue.");
	});
});
