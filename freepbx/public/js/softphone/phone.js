// The browser phone: one SIP.js user agent registered to FreePBX over WSS.
// It knows nothing about Desk or CRM. The UI passes in `state` (made reactive by the caller)
// and `api` (server calls), so the same core runs on /app and, later, on /crm.
import { Inviter, Registerer, RegistererState, SessionState, UserAgent } from "sip.js";
import { getAudioProblems, getAudioReport } from "./audio_check";
import { dialFeatureCode } from "./availability";
import { DndWatch } from "./dnd_watch";
import { advanceStatus, getOutcome, isFinal } from "./status";
import { isDialable, toDialString } from "./numbers";
import { Transfer } from "./transfer";
import { playKeyTone, startRingback, startRingtone, stopTones, unlockAudio } from "./tones";

const CLOSE_AFTER_MS = 3000;
const AUDIO_CHECK_AFTER_MS = 5000;
const NOTES_SAVE_AFTER_MS = 2000;

export function createState() {
	return {
		registered: false,
		phase: "idle", // idle | incoming | active | wrap (after an answered call)
		otherTab: false, // another tab holds the phone (decision 6)
		availability: "Available", // Available or Away, as the PBX last said (spec 006)
		availabilityPending: false, // a DND code call is under way
		status: "", // record status: Queued, Ringing, In Progress, Completed …
		number: "",
		callerName: "", // caller ID name from the PBX, for example "Sales: 0825550142"
		direction: "",
		connectedAt: null,
		endedAt: null,
		notes: "", // saved to the call record while the user types (spec 004 decision 4)
		outcome: "", // a Telephony Call Type, picked after the call
		muted: false, // the user muted the microphone
		held: false, // the caller is on hold and hears the PBX's music
		transferring: "", // the target a transfer is going to, while the PBX moves the caller
		consult: null, // { target, connected }: the colleague called during an attended transfer
		micBlocked: false, // the browser stopped the microphone; unmuting asks for it again
		contact: null, // { doctype, name, title }: the person with this number
		party: null, // { doctype, name, title }: the Customer, Supplier or Lead they belong to
		classification: "", // the number matched nobody, so the user is asked to classify it (spec 010)
		classifyAs: [], // what it can become: Lead, Customer, Supplier (only Lead without ERPNext)
		message: "",
	};
}

export class Softphone {
	constructor({ api, state, notify = () => {} }) {
		this.api = api;
		this.state = state;
		this.notify = notify;
		this.session = null;
		this.callName = Promise.resolve(null);
		this.transfers = new Transfer(this);
		this.dndWatch = new DndWatch(this);
	}

	get callTypes() {
		return this.config?.call_types || [];
	}

	async start() {
		this.config = await this.api.getConfig();
		if (!this.config?.configured) return false;

		this.state.availability = this.config.availability || "Available";
		this.resetAvailability = Boolean(this.config.reset_availability);
		this.stopping = false;
		unlockAudio();
		this.remoteAudio = new Audio();
		this.remoteAudio.autoplay = true;
		this.userAgent = new UserAgent(this.getUserAgentOptions());
		await this.userAgent.start();
		this.registerer = new Registerer(this.userAgent, { expires: 120 });
		this.registerer.stateChange.addListener((registererState) => {
			this.state.registered = registererState === RegistererState.Registered;
			this.log(this.state.registered ? "Ready to make and receive calls!" : "Not registered");
			if (this.state.registered) this.dndWatch.start();
			if (this.state.registered && this.resetAvailability) {
				this.resetAvailability = false;
				this.setAvailability("Available", { force: true });
			}
		});
		await this.registerer.register();
		return true;
	}

	getUserAgentOptions() {
		const config = this.config;
		return {
			uri: UserAgent.makeURI(`sip:${config.extension}@${config.domain}`),
			displayName: config.display_name || config.extension,
			authorizationUsername: config.extension,
			authorizationPassword: config.password,
			transportOptions: { server: config.wss_url },
			sessionDescriptionHandlerFactoryOptions: {
				peerConnectionConfiguration: { iceServers: config.stun ? [{ urls: config.stun }] : [] },
				iceGatheringTimeout: 1000,
			},
			logLevel: "warn",
			delegate: {
				onInvite: (invitation) => this.onInvite(invitation),
				onConnect: () => this.registerer?.register().catch(() => {}),
				onDisconnect: (error) => error && this.scheduleReconnect(),
			},
		};
	}

	async stop() {
		this.stopping = true;
		clearTimeout(this.reconnectTimer);
		this.dndWatch.stop();
		await this.registerer?.unregister().catch(() => {});
		await this.userAgent?.stop().catch(() => {});
		Object.assign(this, { userAgent: null, registerer: null });
		this.state.registered = false;
	}

	scheduleReconnect(attempt = 0) {
		if (this.stopping) return;
		const delay = Math.min(30000, 2000 * 2 ** attempt);
		clearTimeout(this.reconnectTimer);
		this.reconnectTimer = setTimeout(() => {
			this.userAgent.reconnect().catch(() => this.scheduleReconnect(attempt + 1));
		}, delay);
	}

	async call(number) {
		unlockAudio();
		const dial = toDialString(number, this.config);
		if (this.state.otherTab) return this.notify("The phone is open in another tab.");
		if (!this.state.registered) return this.notify("The phone is not connected yet.");
		if (this.session) return this.notify("You are already on a call.");
		if (!isDialable(dial)) return this.notify(`This number cannot be dialed: ${number}`);

		const target = UserAgent.makeURI(`sip:${dial}@${this.config.domain}`);
		const inviter = new Inviter(this.userAgent, target, { ...this.getSessionOptions(), earlyMedia: true });
		this.beginCall(inviter, number, "Outgoing", "active");
		try {
			await inviter.invite({ requestDelegate: this.getInviteDelegate(inviter) });
		} catch (error) {
			this.notify(`Could not start the call: ${error.message}`);
			if (this.session === inviter) this.finishCall("Failed");
		}
	}

	// Away turns DND on, Available turns it off. Frappe stores the status only after the PBX
	// took the code, so it never says Available while DND is on (spec 006 decision 2).
	// `force` dials even when the status looks right, for the daily reset (decision 1b).
	async setAvailability(status, { force = false } = {}) {
		if (this.state.availabilityPending || (status === this.state.availability && !force)) return false;
		const problem = !this.state.registered || this.state.otherTab ? "The phone is not connected yet." : this.session ? "Finish the call first." : "";
		if (problem) {
			this.notify(problem);
			return false;
		}

		const code = status === "Away" ? this.config.dnd_on_code : this.config.dnd_off_code;
		this.state.availabilityPending = true;
		try {
			await dialFeatureCode(this.userAgent, UserAgent.makeURI(`sip:${code}@${this.config.domain}`), this.getSessionOptions());
			const result = await this.api.setAvailability(status);
			this.state.availability = result.availability;
			return true;
		} catch (error) {
			this.notify(`Could not set ${status}: ${error.message}`);
			return false;
		} finally {
			this.state.availabilityPending = false;
		}
	}

	onInvite(invitation) {
		if (this.session) {
			invitation.reject({ statusCode: 486 }).catch(() => {});
			return;
		}
		const number = invitation.remoteIdentity?.uri?.user || "";
		this.beginCall(invitation, number, "Incoming", "incoming");
		this.state.callerName = invitation.remoteIdentity?.displayName || "";
		startRingtone();
	}

	async answer() {
		if (!this.session || this.state.phase !== "incoming") return;
		stopTones();
		try {
			await this.session.accept(this.getSessionOptions());
		} catch (error) {
			this.notify(`Could not answer the call: ${error.message}`);
		}
	}

	decline() {
		if (this.state.phase === "incoming") this.hangUp();
	}

	beginCall(session, number, direction, phase) {
		clearTimeout(this.closeTimer);
		this.flushNotes();
		Object.assign(this.state, { phase, status: direction === "Outgoing" ? "Queued" : "Ringing" });
		Object.assign(this.state, { number, callerName: "", direction, connectedAt: null, contact: null, party: null, classification: "", classifyAs: [] });
		Object.assign(this.state, { muted: false, held: false, transferring: "", consult: null, micBlocked: false, endedAt: null, notes: "", outcome: "" });
		Object.assign(this, { session, answered: false, endedByUs: false, failureCode: null, ringback: false });
		this.callName = this.api
			.startCall(number, direction)
			.then(({ name, contact, party }) => {
				Object.assign(this.state, { contact, party });
				return name;
			})
			.catch((error) => {
				this.log(`Could not create the call log: ${error.message}`);
				return null;
			});
		session.stateChange.addListener((sessionState) => this.onSessionState(session, sessionState));
	}

	getInviteDelegate(inviter) {
		return {
			onProgress: (response) => {
				const code = response.message.statusCode;
				if (code !== 180 && code !== 183) return;
				this.setStatus("Ringing");
				if (code === 183 && response.message.body) {
					stopTones();
					this.attachRemoteAudio(inviter);
				} else if (!this.ringback) {
					this.ringback = true;
					startRingback();
				}
			},
			onReject: (response) => {
				this.failureCode = response.message.statusCode;
			},
		};
	}

	onSessionState(session, sessionState) {
		if (session !== this.session) return;
		if (sessionState === SessionState.Established) {
			stopTones();
			this.answered = true;
			Object.assign(this.state, { phase: "active", connectedAt: Date.now() });
			this.attachRemoteAudio(session);
			this.watchMicrophone(this.getAudioSender()?.track);
			this.audioCheckTimer = setTimeout(() => this.checkAudio(), AUDIO_CHECK_AFTER_MS);
			this.setStatus("In Progress");
		} else if (sessionState === SessionState.Terminated) {
			const { answered, endedByUs, failureCode } = this;
			this.finishCall(getOutcome({ answered, endedByUs, failureCode, direction: this.state.direction }));
		}
	}

	hangUp() {
		const session = this.session;
		if (!session) return;
		stopTones();
		this.endedByUs = true;
		if (session.state === SessionState.Established) session.bye().catch(() => {});
		else if (session instanceof Inviter) session.cancel().catch(() => {});
		else session.reject({ statusCode: 603 }).catch(() => {});
	}

	finishCall(status) {
		stopTones();
		clearTimeout(this.audioCheckTimer);
		this.setStatus(status);
		this.session = null;
		this.transfers.finish();
		Object.assign(this.state, { endedAt: Date.now(), muted: false, held: false, transferring: "" });
		if (this.remoteAudio) this.remoteAudio.srcObject = null;
		if (this.answered) this.state.phase = "wrap";
		else this.closeTimer = setTimeout(() => this.close(), CLOSE_AFTER_MS);
	}

	// Closing without Save and close keeps the call and its notes, with no outcome (decision 8).
	close() {
		if (this.session) return;
		clearTimeout(this.closeTimer);
		this.flushNotes();
		const { registered, otherTab, availability, availabilityPending } = this.state;
		Object.assign(this.state, createState(), { registered, otherTab, availability, availabilityPending });
	}

	// Updates are chained so they reach the server in order.
	setStatus(status) {
		const next = advanceStatus(this.state.status, status);
		if (next === this.state.status) return;
		this.state.status = next;
		this.callName = this.callName.then(async (name) => {
			if (!name) return name;
			const result = await this.api.updateCall(name, next).catch((error) => this.log(error.message));
			if (result?.classification) Object.assign(this.state, { classification: result.classification, classifyAs: result.classify_as || [] });
			return name;
		});
		if (isFinal(next)) this.log(`Call ended: ${next}`);
	}

	setNotes(notes) {
		this.state.notes = notes;
		this.notesDirty = true;
		clearTimeout(this.notesTimer);
		this.notesTimer = setTimeout(() => this.flushNotes(), NOTES_SAVE_AFTER_MS);
	}

	flushNotes() {
		if (this.notesDirty) this.saveWrapUp().catch((error) => this.log(`Could not save the notes: ${error.message}`));
	}

	// Chained after the status updates, so the record exists before its notes are saved.
	saveWrapUp() {
		clearTimeout(this.notesTimer);
		this.notesDirty = false;
		const { notes, outcome } = this.state;
		const previous = this.callName;
		const saving = previous.then((name) => name && this.api.saveWrapUp(name, notes, outcome));
		this.callName = saving.catch(() => {}).then(() => previous);
		return saving;
	}

	// Resolves to the new task, so the UI can say who it is for.
	async addTask(title, dueDate) {
		const name = await this.callName;
		if (!name) throw new Error("The call was not saved, so the task cannot be linked to it.");
		return this.api.addTask(name, title, dueDate);
	}

	async disregardNumber() {
		await this.api.disregardNumber(this.state.classification);
		this.state.classification = "";
	}

	// Makes the Lead, Customer or Supplier, or adds the number to an existing one (`existing`).
	async classifyNumber(classifyAs, { name = "", existing = "" } = {}) {
		const result = await this.api.classifyNumber(this.state.classification, classifyAs, name, existing);
		this.state.classification = "";
		return result;
	}

	async saveAndClose() {
		try {
			await this.saveWrapUp();
			this.close();
		} catch (error) {
			this.notify(`Could not save the call: ${error.message}`);
		}
	}

	getAudioSender() {
		const peerConnection = this.session?.sessionDescriptionHandler?.peerConnection;
		return peerConnection?.getSenders().find((sender) => sender.track?.kind === "audio");
	}

	// The browser can mute or end the microphone on its own (a device change, the computer
	// muting input). Show it, so the user can unmute and get a fresh microphone.
	watchMicrophone(track) {
		if (!track) return;
		const update = () => (this.state.micBlocked = track.muted || track.readyState === "ended");
		track.addEventListener("mute", update);
		track.addEventListener("unmute", update);
		track.addEventListener("ended", update);
		update();
	}

	async toggleMute() {
		const sender = this.getAudioSender();
		if (!sender) return;
		if (this.state.micBlocked) return this.restoreMicrophone(sender);
		this.state.muted = !this.state.muted;
		this.applyHoldAndMute();
	}

	// Hold is a re-INVITE with a sendonly offer, so the PBX plays music to the caller (decision 2).
	// The flag changes only when the PBX accepts, so the card never shows a hold that did not happen.
	async toggleHold() {
		const session = this.session;
		if (session?.state !== SessionState.Established || this.holdPending) return;
		const hold = !this.state.held;
		if (this.userAgent && !this.userAgent.isConnected()) {
			const action = hold ? "put on hold" : "taken off hold";
			return this.notify(`The phone has lost its connection to the PBX, so the caller cannot be ${action}. It is reconnecting.`);
		}
		this.holdPending = true;
		session.sessionDescriptionHandlerOptionsReInvite = { ...session.sessionDescriptionHandlerOptionsReInvite, hold };
		try {
			await new Promise((resolve, reject) => {
				const onReject = (response) => reject(new Error(response.message.reasonPhrase));
				session.invite({ requestDelegate: { onAccept: resolve, onReject } }).catch(reject);
			});
			if (session !== this.session) return;
			this.state.held = hold;
			this.applyHoldAndMute();
		} catch (error) {
			session.sessionDescriptionHandlerOptionsReInvite = { ...session.sessionDescriptionHandlerOptionsReInvite, hold: !hold };
			await this.rollBackOffer(session);
			this.notify(hold ? `Could not put the caller on hold: ${error.message}` : `Could not take the caller off hold: ${error.message}`);
		} finally {
			this.holdPending = false;
		}
	}

	// SIP.js's browser handler has no rollbackDescription, so after a re-INVITE that failed (for
	// example 408 when the PBX connection dropped) the browser stays in have-local-offer and every
	// later re-INVITE fails. Rolling back returns it to the call's last agreed audio.
	async rollBackOffer(session) {
		const peerConnection = session.sessionDescriptionHandler?.peerConnection;
		if (peerConnection?.signalingState !== "have-local-offer") return;
		await peerConnection.setLocalDescription({ type: "rollback" }).catch((error) => this.log(`Could not roll back the offer: ${error.message}`));
	}

	// While on hold we neither send nor play audio, as SIP.js's own SessionManager does.
	applyHoldAndMute() {
		const peerConnection = this.session?.sessionDescriptionHandler?.peerConnection;
		if (!peerConnection) return;
		const { held, muted } = this.state;
		peerConnection.getSenders().forEach((sender) => sender.track && (sender.track.enabled = !held && !muted));
		peerConnection.getReceivers().forEach((receiver) => receiver.track && (receiver.track.enabled = !held));
	}

	// Menu digits go as RFC 4733 telephone events in the audio stream (decision 3).
	sendDigit(digit) {
		if (!/^[0-9*#]$/.test(digit) || this.state.status !== "In Progress") return false;
		const sent = this.session?.sessionDescriptionHandler?.sendDtmf(digit);
		if (sent) playKeyTone(digit);
		else this.notify("Could not send the tone.");
		return Boolean(sent);
	}

	async restoreMicrophone(sender) {
		try {
			const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
			const track = stream.getAudioTracks()[0];
			const oldTrack = sender.track;
			await sender.replaceTrack(track);
			oldTrack?.stop();
			this.state.muted = false;
			this.applyHoldAndMute();
			this.watchMicrophone(track);
		} catch (error) {
			this.notify(`Could not turn the microphone back on: ${error.message}`);
		}
	}

	// Logs what the browser sends and receives, and warns when the other side cannot hear us.
	async checkAudio() {
		const report = await getAudioReport(this.session);
		if (!report) return null;
		console.log("FreePBX: audio check", JSON.stringify(report));
		const problems = getAudioProblems(report);
		if (problems.length && !this.state.micBlocked) {
			console.warn("FreePBX: the other side may not hear you:", problems.join(" "));
			this.notify(`The other side may not hear you. ${problems[0]}`);
		}
		return { report, problems };
	}

	attachRemoteAudio(session) {
		const peerConnection = session.sessionDescriptionHandler?.peerConnection;
		if (!peerConnection || !this.remoteAudio) return;
		const stream = new MediaStream();
		peerConnection.getReceivers().forEach((receiver) => receiver.track && stream.addTrack(receiver.track));
		this.remoteAudio.srcObject = stream;
		this.remoteAudio.play().catch(() => {});
	}

	getSessionOptions() {
		return { sessionDescriptionHandlerOptions: { constraints: { audio: true, video: false } } };
	}

	log(message) {
		this.state.message = message;
		console.log(`FreePBX: ${message}`);
	}
}
