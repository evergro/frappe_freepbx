import { afterEach, describe, expect, it, vi } from "vitest";
import { createState, Softphone } from "./phone";

function makeTrack(muted = false) {
	const track = new EventTarget();
	Object.assign(track, { kind: "audio", enabled: true, muted, readyState: "live", stop: vi.fn() });
	return track;
}

function makePhone(track) {
	const sender = { track, replaceTrack: vi.fn(async (next) => (sender.track = next)) };
	const notify = vi.fn();
	const phone = new Softphone({ api: {}, state: createState(), notify });
	phone.session = { sessionDescriptionHandler: { peerConnection: { getSenders: () => [sender], getReceivers: () => [] } } };
	phone.watchMicrophone(track);
	return { phone, sender, notify };
}

describe("microphone", () => {
	afterEach(() => vi.unstubAllGlobals());

	it("mutes and unmutes the track we send", async () => {
		const track = makeTrack();
		const { phone } = makePhone(track);
		await phone.toggleMute();
		expect([phone.state.muted, track.enabled]).toEqual([true, false]);
		await phone.toggleMute();
		expect([phone.state.muted, track.enabled]).toEqual([false, true]);
	});

	it("shows a microphone the browser muted, and gets a new one on unmute", async () => {
		const blocked = makeTrack(true);
		const fresh = makeTrack(false);
		vi.stubGlobal("navigator", { mediaDevices: { getUserMedia: vi.fn(async () => ({ getAudioTracks: () => [fresh] })) } });
		const { phone, sender } = makePhone(blocked);
		expect(phone.state.micBlocked).toBe(true);

		await phone.toggleMute();
		expect(sender.replaceTrack).toHaveBeenCalledWith(fresh);
		expect(blocked.stop).toHaveBeenCalled();
		expect(phone.state.micBlocked).toBe(false);
	});

	it("notices when the browser mutes the microphone during a call", () => {
		const track = makeTrack();
		const { phone } = makePhone(track);
		track.muted = true;
		track.dispatchEvent(new Event("mute"));
		expect(phone.state.micBlocked).toBe(true);
	});

	it("says so when the microphone cannot be turned back on", async () => {
		vi.stubGlobal("navigator", { mediaDevices: { getUserMedia: vi.fn(async () => Promise.reject(new Error("Permission denied"))) } });
		const { phone, notify } = makePhone(makeTrack(true));
		await phone.toggleMute();
		expect(notify).toHaveBeenCalledWith("Could not turn the microphone back on: Permission denied");
	});
});
