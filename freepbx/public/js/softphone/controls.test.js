import { describe, expect, it, vi } from "vitest";
import { SessionState } from "sip.js";
import { createState, Softphone } from "./phone";
import { playKeyTone } from "./tones";

vi.mock("./tones", () => ({ playKeyTone: vi.fn(), startRingback: vi.fn(), startRingtone: vi.fn(), stopTones: vi.fn(), unlockAudio: vi.fn() }));

function makePhone({ accept = true } = {}) {
	const sendTrack = { enabled: true };
	const playTrack = { enabled: true };
	const session = {
		state: SessionState.Established,
		sessionDescriptionHandlerOptionsReInvite: {},
		invite: vi.fn(async ({ requestDelegate }) => {
			if (accept) requestDelegate.onAccept();
			else requestDelegate.onReject({ message: { reasonPhrase: "Not Acceptable Here" } });
		}),
		sessionDescriptionHandler: {
			sendDtmf: vi.fn(() => true),
			peerConnection: { getSenders: () => [{ track: sendTrack }], getReceivers: () => [{ track: playTrack }] },
		},
	};
	const notify = vi.fn();
	const phone = new Softphone({ api: {}, state: createState(), notify });
	phone.session = session;
	phone.state.status = "In Progress";
	return { phone, session, sendTrack, playTrack, notify };
}

describe("hold", () => {
	it("holds with a re-INVITE and stops sending and playing audio", async () => {
		const { phone, session, sendTrack, playTrack } = makePhone();
		await phone.toggleHold();
		expect(session.sessionDescriptionHandlerOptionsReInvite.hold).toBe(true);
		expect([phone.state.held, sendTrack.enabled, playTrack.enabled]).toEqual([true, false, false]);

		await phone.toggleHold();
		expect(session.sessionDescriptionHandlerOptionsReInvite.hold).toBe(false);
		expect([phone.state.held, sendTrack.enabled, playTrack.enabled]).toEqual([false, true, true]);
	});

	it("stays off hold and says so when the PBX refuses", async () => {
		const { phone, session, notify } = makePhone({ accept: false });
		await phone.toggleHold();
		expect(phone.state.held).toBe(false);
		expect(session.sessionDescriptionHandlerOptionsReInvite.hold).toBe(false);
		expect(notify).toHaveBeenCalledWith("Could not put the caller on hold: Not Acceptable Here");
	});

	it("keeps the microphone off when taken off hold while muted", async () => {
		const { phone, sendTrack } = makePhone();
		phone.state.muted = true;
		await phone.toggleHold();
		await phone.toggleHold();
		expect(sendTrack.enabled).toBe(false);
	});
});

describe("hold when the PBX does not answer", () => {
	it("rolls back the offer, so a later hold can still be sent", async () => {
		const { phone, session, notify } = makePhone({ accept: false });
		const peerConnection = session.sessionDescriptionHandler.peerConnection;
		peerConnection.signalingState = "have-local-offer";
		peerConnection.setLocalDescription = vi.fn(async () => (peerConnection.signalingState = "stable"));
		await phone.toggleHold();
		expect(peerConnection.setLocalDescription).toHaveBeenCalledWith({ type: "rollback" });
		expect(peerConnection.signalingState).toBe("stable");
		expect(phone.state.held).toBe(false);
		expect(notify).toHaveBeenCalledWith("Could not put the caller on hold: Not Acceptable Here");
	});

	it("does not send a hold while the phone has no connection to the PBX", async () => {
		const { phone, session, notify } = makePhone();
		phone.userAgent = { isConnected: () => false };
		await phone.toggleHold();
		expect(session.invite).not.toHaveBeenCalled();
		expect(notify).toHaveBeenCalledWith("The phone has lost its connection to the PBX, so the caller cannot be put on hold. It is reconnecting.");
	});
});

describe("keypad", () => {
	it("sends a digit as a telephone event", () => {
		const { phone, session } = makePhone();
		expect(phone.sendDigit("1")).toBe(true);
		expect(session.sessionDescriptionHandler.sendDtmf).toHaveBeenCalledWith("1");
		expect(playKeyTone).toHaveBeenCalledWith("1");
	});

	it("ignores anything that is not a key on the keypad", () => {
		const { phone, session } = makePhone();
		expect(phone.sendDigit("A")).toBe(false);
		expect(session.sessionDescriptionHandler.sendDtmf).not.toHaveBeenCalled();
		expect(playKeyTone).not.toHaveBeenCalledWith("A");
	});
});

describe("hang up", () => {
	it("clears hold and mute", async () => {
		const { phone } = makePhone();
		phone.callName = Promise.resolve(null);
		phone.state.muted = true;
		await phone.toggleHold();
		phone.answered = true;
		phone.finishCall("Completed");
		expect([phone.state.held, phone.state.muted]).toEqual([false, false]);
	});
});
