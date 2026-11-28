// Finds out why the other side cannot hear us: no microphone track, a muted or ended track,
// a media direction without "send", or no audio packets leaving the browser.
export async function getAudioReport(session) {
	const peerConnection = session?.sessionDescriptionHandler?.peerConnection;
	if (!peerConnection) return null;

	const sender = peerConnection.getSenders().find((item) => item.track?.kind === "audio");
	const transceiver = peerConnection.getTransceivers().find((item) => item.sender === sender);
	const stats = await peerConnection.getStats();
	const report = {
		track: sender?.track ? describeTrack(sender.track) : null,
		direction: transceiver?.currentDirection || null,
		localSdpDirection: getSdpDirection(peerConnection.localDescription?.sdp),
		remoteSdpDirection: getSdpDirection(peerConnection.remoteDescription?.sdp),
		packetsSent: 0,
		packetsReceived: 0,
		candidatePair: null,
	};
	stats.forEach((entry) => readStat(entry, stats, report));
	return report;
}

function describeTrack(track) {
	return { label: track.label, enabled: track.enabled, muted: track.muted, readyState: track.readyState };
}

function readStat(entry, stats, report) {
	if (entry.type === "outbound-rtp" && entry.kind === "audio") report.packetsSent += entry.packetsSent || 0;
	if (entry.type === "inbound-rtp" && entry.kind === "audio") report.packetsReceived += entry.packetsReceived || 0;
	if (entry.type === "candidate-pair" && entry.nominated && entry.state === "succeeded") {
		const local = stats.get(entry.localCandidateId);
		const remote = stats.get(entry.remoteCandidateId);
		report.candidatePair = `${local?.candidateType}/${local?.protocol} -> ${remote?.candidateType}`;
	}
}

export function getSdpDirection(sdp) {
	const audio = String(sdp || "").split(/\r?\nm=/).find((section) => section.startsWith("audio") || section.startsWith("m=audio"));
	const match = audio?.match(/a=(sendrecv|sendonly|recvonly|inactive)/);
	return audio ? (match ? match[1] : "sendrecv") : null;
}

// Plain English reasons the other side cannot hear us. Empty when audio is going out.
export function getAudioProblems(report) {
	if (!report) return [];
	const problems = [];
	if (!report.track) problems.push("The browser is not sending a microphone track.");
	else if (report.track.readyState !== "live") problems.push("The microphone track has ended.");
	else if (report.track.muted || !report.track.enabled) problems.push("The microphone is muted by the browser or the computer. Click the microphone on the card to turn it back on.");
	if (["recvonly", "inactive"].includes(report.direction)) problems.push(`The call only receives audio (${report.direction}).`);
	if (["sendonly", "inactive"].includes(report.remoteSdpDirection)) problems.push(`The PBX answered ${report.remoteSdpDirection}, so it does not take our audio.`);
	if (!problems.length && !report.packetsSent) problems.push("No audio packets have left the browser.");
	return problems;
}
