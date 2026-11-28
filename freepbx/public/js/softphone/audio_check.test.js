import { describe, expect, it } from "vitest";
import { getAudioProblems, getSdpDirection } from "./audio_check";

const healthy = {
	track: { label: "Default", enabled: true, muted: false, readyState: "live" },
	direction: "sendrecv",
	remoteSdpDirection: "sendrecv",
	packetsSent: 250,
};

describe("getSdpDirection", () => {
	it("reads the audio direction, defaulting to sendrecv", () => {
		expect(getSdpDirection("v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\na=recvonly\r\n")).toBe("recvonly");
		expect(getSdpDirection("v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\na=rtpmap:111 opus/48000/2\r\n")).toBe("sendrecv");
		expect(getSdpDirection("")).toBe(null);
	});
});

describe("getAudioProblems", () => {
	it("finds nothing wrong when audio is going out", () => {
		expect(getAudioProblems(healthy)).toEqual([]);
	});

	it("names a muted microphone", () => {
		expect(getAudioProblems({ ...healthy, track: { ...healthy.track, muted: true } })[0]).toMatch(/muted/);
	});

	it("names a PBX that answered without taking our audio", () => {
		expect(getAudioProblems({ ...healthy, remoteSdpDirection: "sendonly" })[0]).toMatch(/PBX answered sendonly/);
	});

	it("names a call where no packets leave the browser", () => {
		expect(getAudioProblems({ ...healthy, packetsSent: 0 })).toEqual(["No audio packets have left the browser."]);
	});
});
