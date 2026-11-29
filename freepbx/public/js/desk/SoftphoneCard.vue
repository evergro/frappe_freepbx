<template>
	<div
		v-if="state.phase === 'idle' && state.otherTab"
		class="freepbx-phone freepbx-phone--pill"
		role="region"
		:aria-label="__('Softphone')"
	>
		<span>{{ __("Phone is open in another tab") }}</span>
		<button class="freepbx-phone__text-button freepbx-phone__green" @click="useHere()">{{ __("Use here") }}</button>
	</div>

	<div
		v-else-if="state.phase !== 'idle' && minimized"
		class="freepbx-phone freepbx-phone--pill"
		role="region"
		:aria-label="__('Softphone')"
		@click="minimized = false"
	>
		<span class="freepbx-phone__avatar freepbx-phone__avatar--small" v-html="icons.user" />
		<strong class="freepbx-phone__pill-name">{{ caller }}</strong>
		<span v-if="ended" class="freepbx-phone__ended">{{ status }}</span>
		<template v-else-if="ringing">
			<button class="freepbx-phone__round freepbx-phone__green freepbx-phone__round--small" :title="__('Accept')" @click.stop="phone.answer()" v-html="icons.phone" />
			<button class="freepbx-phone__round freepbx-phone__red freepbx-phone__round--small freepbx-phone__hang-up-icon" :title="__('Reject')" @click.stop="phone.decline()" v-html="icons.phone" />
		</template>
		<template v-else>
			<span class="freepbx-phone__timer">{{ timer || status }}</span>
			<button class="freepbx-phone__round freepbx-phone__red freepbx-phone__round--small freepbx-phone__hang-up-icon" :title="__('Hang up')" @click.stop="phone.hangUp()" v-html="icons.phone" />
		</template>
	</div>

	<section
		v-else-if="state.phase !== 'idle'"
		class="freepbx-phone freepbx-phone--popup"
		:class="{ 'freepbx-phone--held': state.held }"
		:style="position"
		role="region"
		:aria-label="__('Softphone')"
	>
		<div class="freepbx-phone__drag" @pointerdown="startDrag">
			<div class="freepbx-phone__window-buttons">
				<button :title="__('Minimise')" @click="minimized = true" v-html="icons.minimize" />
				<button v-if="ended" :title="__('Close')" @click="phone.close()" v-html="icons.close" />
			</div>
			<div class="freepbx-phone__avatar" :class="{ 'freepbx-phone__avatar--ringing': ringing }" v-html="icons.user" />
			<strong class="freepbx-phone__name">{{ caller }}</strong>
			<small v-if="state.party" class="freepbx-phone__party">{{ __(state.party.doctype) }}: {{ state.party.name }}</small>
			<small class="freepbx-phone__number">{{ state.number }}</small>
			<span class="freepbx-phone__status" :class="{ 'freepbx-phone__ended': ended && !wrapping }">{{ timer || status }}</span>
		</div>

		<div class="freepbx-phone__controls">
			<template v-if="ringing">
				<button class="freepbx-phone__text-button freepbx-phone__green" @click="phone.answer()">
					<span v-html="icons.phone" />{{ __("Accept") }}
				</button>
				<button class="freepbx-phone__text-button freepbx-phone__red" @click="phone.decline()">
					<span class="freepbx-phone__hang-up-icon" v-html="icons.phone" />{{ __("Reject") }}
				</button>
			</template>
			<div v-else-if="connected && state.consult" class="freepbx-phone__consult">
				<p>
					{{
						state.consult.connected
							? __("Speaking to {0}. {1} is on hold.", [state.consult.target, caller])
							: __("Calling {0}... {1} is on hold.", [state.consult.target, caller])
					}}
				</p>
				<div class="freepbx-phone__row">
					<button class="freepbx-phone__text-button freepbx-phone__secondary" @click="phone.transfers.back()">{{ __("Back to caller") }}</button>
					<button class="freepbx-phone__text-button freepbx-phone__green" :disabled="!state.consult.connected || Boolean(state.transferring)" @click="phone.transfers.complete()">
						{{ __("Complete transfer") }}
					</button>
				</div>
			</div>
			<template v-else-if="connected">
				<button
					class="freepbx-phone__round"
					:class="{ 'freepbx-phone__red': micOff }"
					:title="micTitle"
					:aria-pressed="micOff"
					@click="phone.toggleMute()"
					v-html="micOff ? icons.micOff : icons.mic"
				/>
				<button
					class="freepbx-phone__round"
					:class="{ 'freepbx-phone__amber': state.held }"
					:title="state.held ? __('Resume') : __('Hold')"
					:aria-pressed="state.held"
					@click="phone.toggleHold()"
					v-html="state.held ? icons.play : icons.pause"
				/>
				<button
					class="freepbx-phone__round"
					:class="{ 'freepbx-phone__pressed': panel === 'keypad' }"
					:title="__('Keypad')"
					:aria-pressed="panel === 'keypad'"
					@click="togglePanel('keypad')"
					v-html="icons.keypad"
				/>
				<button
					class="freepbx-phone__round"
					:class="{ 'freepbx-phone__pressed': panel === 'transfer' }"
					:title="__('Transfer')"
					:aria-pressed="panel === 'transfer'"
					:disabled="Boolean(state.transferring)"
					@click="togglePanel('transfer')"
					v-html="icons.transfer"
				/>
				<button
					class="freepbx-phone__round"
					:class="{ 'freepbx-phone__pressed': panel === 'task' }"
					:title="__('Add task')"
					:aria-label="__('Add task')"
					:aria-pressed="panel === 'task'"
					@click="togglePanel('task')"
					v-html="icons.addTask"
				/>
				<button class="freepbx-phone__round freepbx-phone__red freepbx-phone__hang-up-icon" :title="__('Hang up')" @click="phone.hangUp()" v-html="icons.phone" />
			</template>
			<template v-else-if="wrapping">
				<button
					class="freepbx-phone__round"
					:class="{ 'freepbx-phone__pressed': panel === 'task' }"
					:title="__('Add task')"
					:aria-label="__('Add task')"
					:aria-pressed="panel === 'task'"
					@click="togglePanel('task')"
					v-html="icons.addTask"
				/>
			</template>
			<button v-else-if="!ended" class="freepbx-phone__text-button freepbx-phone__red" @click="phone.hangUp()">
				<span class="freepbx-phone__hang-up-icon" v-html="icons.phone" />{{ __("Cancel") }}
			</button>
		</div>
		<div v-if="connected && panel === 'transfer'" class="freepbx-phone__transfer" role="group" :aria-label="__('Transfer')">
			<div class="freepbx-phone__segment">
				<button :aria-pressed="transfer.mode === 'blind'" @click="transfer.mode = 'blind'">{{ __("Blind") }}</button>
				<button :aria-pressed="transfer.mode === 'attended'" @click="transfer.mode = 'attended'">{{ __("Attended") }}</button>
			</div>
			<p class="freepbx-phone__hint">
				{{
					transfer.mode === "blind"
						? __("Blind sends the caller straight over. You drop off.")
						: __("Attended lets you speak to them first. The caller waits on hold.")
				}}
			</p>
			<p v-if="transfer.loading" class="freepbx-phone__hint">{{ __("Loading...") }}</p>
			<p v-else-if="!transfer.ringGroups.length && !transfer.colleagues.length" class="freepbx-phone__hint">
				{{ __("Nobody to transfer to. Add ring groups in FreePBX Settings.") }}
			</p>
			<button v-for="group in transfer.ringGroups" :key="'group-' + group.number" class="freepbx-phone__target" @click="pickTarget(group.number, group.label)">
				<span>{{ group.label }}</span><small>{{ __("Ring group") }}</small>
			</button>
			<button v-for="colleague in transfer.colleagues" :key="colleague.extension" class="freepbx-phone__target" @click="pickTarget(colleague.extension, colleague.name)">
				<span>{{ colleague.name }}</span><small>{{ __("Ext {0} · {1}", [colleague.extension, __(colleague.status)]) }}</small>
			</button>
		</div>
		<div v-if="connected && panel === 'keypad'" class="freepbx-phone__keypad" role="group" :aria-label="__('Keypad')">
			<button v-for="key in keys" :key="key" :class="{ 'freepbx-phone__key--pressed': pressedKey === key }" @click="pressKey(key)">
				{{ key }}
			</button>
		</div>
		<p v-if="connected && state.micBlocked" class="freepbx-phone__warning">
			{{ __("Your microphone stopped. Click the microphone to turn it back on.") }}
		</p>

		<div v-if="connected || wrapping" class="freepbx-phone__wrap-up">
			<div v-if="wrapping && state.classification" class="freepbx-phone__classify" role="group" :aria-label="__('Classify this number')">
				<p class="freepbx-phone__classify-title">{{ __("Classify this number") }}</p>
				<p class="freepbx-phone__classify-hint">{{ __("{0} is not on any record yet.", [state.number]) }}</p>
				<form v-if="classify.as" class="freepbx-phone__task" @submit.prevent="makeRecord">
					<input
						v-model="classify.name"
						class="freepbx-phone__field"
						:placeholder="classify.as === 'Lead' ? __('Their name') : __('{0} name', [__(classify.as)])"
						:aria-label="__('{0} name', [__(classify.as)])"
						required
						@input="findRecords"
					/>
					<button
						v-for="record in classify.matches"
						:key="record.name"
						type="button"
						class="freepbx-phone__text-button freepbx-phone__secondary"
						:disabled="classifying"
						@click="addToRecord(record)"
					>
						{{ __("Add to {0}", [record.title]) }}
					</button>
					<div class="freepbx-phone__row">
						<button type="button" class="freepbx-phone__text-button freepbx-phone__secondary" @click="classify.as = ''">{{ __("Back") }}</button>
						<button type="submit" class="freepbx-phone__text-button freepbx-phone__primary" :disabled="classifying">
							{{ __("Make {0}", [__(classify.as)]) }}
						</button>
					</div>
				</form>
				<div v-else class="freepbx-phone__choices">
					<button
						v-for="choice in state.classifyAs"
						:key="choice"
						class="freepbx-phone__text-button freepbx-phone__secondary"
						:disabled="classifying"
						@click="startClassify(choice)"
					>
						{{ __(choice) }}
					</button>
					<button class="freepbx-phone__text-button freepbx-phone__secondary" :disabled="classifying" @click="disregard">{{ __("Disregard") }}</button>
				</div>
			</div>
			<select v-if="wrapping && phone.callTypes.length" v-model="state.outcome" class="freepbx-phone__field" :aria-label="__('Call outcome')">
				<option value="">{{ __("Outcome") }}</option>
				<option v-for="callType in phone.callTypes" :key="callType" :value="callType">{{ __(callType) }}</option>
			</select>
			<label class="freepbx-phone__label" for="freepbx-phone-notes">{{ __("Notes") }}</label>
			<textarea
				id="freepbx-phone-notes"
				class="freepbx-phone__field"
				rows="3"
				:value="state.notes"
				:placeholder="wrapping ? __('Anything to add to the notes?') : __('Notes for this call')"
				@input="phone.setNotes($event.target.value)"
			/>
			<form v-if="panel === 'task'" class="freepbx-phone__task" @submit.prevent="saveTask">
				<input v-model="task.title" class="freepbx-phone__field" required :placeholder="__('What needs doing?')" :aria-label="__('Task')" />
				<div v-if="useDeskDatePicker" ref="dueDateField" class="freepbx-phone__date"></div>
				<input v-else v-model="task.dueDate" type="date" class="freepbx-phone__field" :aria-label="__('Due date')" />
				<div class="freepbx-phone__row">
					<button type="button" class="freepbx-phone__text-button freepbx-phone__secondary" @click="panel = null">{{ __("Cancel") }}</button>
					<button type="submit" class="freepbx-phone__text-button freepbx-phone__primary" :disabled="task.saving">{{ __("Add task") }}</button>
				</div>
			</form>
			<button v-if="wrapping" class="freepbx-phone__text-button freepbx-phone__primary" @click="phone.saveAndClose()">
				{{ __("Save and close") }}
			</button>
		</div>
	</section>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from "vue";
import { getCallerLabel } from "../softphone/caller";
import { ENDED_LABELS, isFinal } from "../softphone/status";
import { icons } from "./icons";

// `notify(message, indicator)` shows a message the page's own way. Desk has a Date control
// for the due date; /crm does not, so there the card uses the browser's date input.
const props = defineProps({ phone: Object, state: Object, useHere: Function, notify: Function, useDeskDatePicker: Boolean });

const now = ref(Date.now());
const ticker = setInterval(() => (now.value = Date.now()), 1000);
onBeforeUnmount(() => clearInterval(ticker));

const minimized = ref(false);
// The keypad, the transfer list and the task form share the space under the buttons, so only
// one is open at a time: opening one closes the others.
const panel = ref(null); // null | "keypad" | "transfer" | "task"
const task = reactive({ title: "", dueDate: "", saving: false });
watch(
	() => props.state.phase,
	(phase) => {
		if (phase !== "idle") return;
		panel.value = null;
		Object.assign(task, { title: "", dueDate: "" });
	},
);

function togglePanel(name) {
	panel.value = panel.value === name ? null : name;
	if (panel.value === "transfer") loadTransferTargets();
	if (panel.value === "task") nextTick(mountDueDate);
}

// Desk's own Date control, so the due date uses the same calendar and date format as every
// Date field in Desk (spec 004, decision 6a). Its value is always YYYY-MM-DD.
const dueDateField = ref(null);
function mountDueDate() {
	if (!props.useDeskDatePicker || !dueDateField.value) return;
	const control = frappe.ui.form.make_control({
		parent: dueDateField.value,
		df: {
			fieldtype: "Date",
			fieldname: "due_date",
			placeholder: __("Due date"),
			onchange: () => (task.dueDate = control.get_value() || ""),
		},
		only_input: true,
		render_input: true,
	});
	control.$input.attr("aria-label", __("Due date"));
	// The card sits at the bottom of the screen, so the calendar opens upwards.
	control.datepicker.update("position", "top right");
	control.set_value(task.dueDate);
}

// A server error already shows Frappe's message, so the form only stays open to try again.
async function saveTask() {
	task.saving = true;
	try {
		const result = await props.phone.addTask(task.title, task.dueDate);
		const message = result.reference_title ? __("Task added to {0}", [result.reference_title]) : __("Task added");
		props.notify(message, "green");
		panel.value = null;
		Object.assign(task, { title: "", dueDate: "" });
	} catch (error) {
		if (error instanceof Error) props.notify(error.message, "red");
	} finally {
		task.saving = false;
	}
}

// Spec 010: a number that matched nobody becomes a Lead, Customer or Supplier, or is disregarded.
const classifying = ref(false);
const classify = reactive({ as: "", name: "", matches: [] });
let findTimer = null;

function startClassify(choice) {
	Object.assign(classify, { as: choice, name: "", matches: [] });
}

// A Customer or Supplier may already exist: typing its name offers to add the number to it.
function findRecords() {
	clearTimeout(findTimer);
	if (classify.as === "Lead" || classify.name.trim().length < 2) return (classify.matches = []);
	const doctype = classify.as;
	findTimer = setTimeout(async () => {
		const matches = await props.phone.api.findRecords(doctype, classify.name.trim()).catch(() => []);
		if (classify.as === doctype) classify.matches = matches;
	}, 300);
}

function makeRecord() {
	return runClassify(() => props.phone.classifyNumber(classify.as, { name: classify.name.trim() }));
}

function addToRecord(record) {
	return runClassify(() => props.phone.classifyNumber(classify.as, { existing: record.name }));
}

async function runClassify(action) {
	classifying.value = true;
	try {
		const result = await action();
		props.notify(__("{0} {1} now has this number and its calls", [__(result.doctype), result.title]), "green");
		Object.assign(classify, { as: "", name: "", matches: [] });
	} catch (error) {
		if (error instanceof Error) props.notify(error.message, "red");
	} finally {
		classifying.value = false;
	}
}

async function disregard() {
	classifying.value = true;
	try {
		const number = props.state.number;
		await props.phone.disregardNumber();
		props.notify(__("{0} will not be asked about again.", [number]), "green");
	} catch (error) {
		if (error instanceof Error) props.notify(error.message, "red");
	} finally {
		classifying.value = false;
	}
}

const transfer = reactive({ mode: "blind", loading: false, ringGroups: [], colleagues: [] });

async function loadTransferTargets() {
	transfer.loading = true;
	try {
		const targets = await props.phone.api.getTransferTargets();
		Object.assign(transfer, { ringGroups: targets.ring_groups, colleagues: targets.colleagues });
	} catch {
		if (panel.value === "transfer") panel.value = null;
	} finally {
		transfer.loading = false;
	}
}

function pickTarget(number, label) {
	panel.value = null;
	if (transfer.mode === "blind") props.phone.transfers.blind(number, label);
	else props.phone.transfers.consult(number, label);
}

const keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"];
const pressedKey = ref(null);
let pressedTimer = null;

function pressKey(key) {
	if (!props.phone.sendDigit(key)) return;
	pressedKey.value = key;
	clearTimeout(pressedTimer);
	pressedTimer = setTimeout(() => (pressedKey.value = null), 150);
}

// While the keypad is open the computer's number keys, * and # press it too, except when
// the user is typing in a field such as the notes.
function onKeyDown(event) {
	const typing = event.target.closest?.("input, textarea, select, [contenteditable]");
	if (typing || event.ctrlKey || event.metaKey || event.altKey || !keys.includes(event.key)) return;
	event.preventDefault();
	pressKey(event.key);
}

watch(
	() => panel.value === "keypad",
	(open) => (open ? window.addEventListener("keydown", onKeyDown) : window.removeEventListener("keydown", onKeyDown)),
);
onBeforeUnmount(() => window.removeEventListener("keydown", onKeyDown));
watch(
	() => props.state.phase,
	(phase) => phase === "incoming" && (minimized.value = false),
);

const ended = computed(() => isFinal(props.state.status));
const wrapping = computed(() => props.state.phase === "wrap");
const ringing = computed(() => props.state.phase === "incoming" && !ended.value);
const connected = computed(() => props.state.status === "In Progress");
const micOff = computed(() => props.state.muted || props.state.micBlocked);
const micTitle = computed(() => (micOff.value ? __("Unmute") : __("Mute")));
const caller = computed(
	() => getCallerLabel(props.state.callerName, props.state.number, (props.state.contact || props.state.party)?.title) || __("Unknown"),
);

const status = computed(() => {
	const value = props.state.status;
	if (wrapping.value) return `${__("Call ended")} · ${callLength.value}`;
	if (ended.value) return __(ENDED_LABELS[value]);
	if (ringing.value) return __("Incoming call...");
	if (value === "Ringing") return __("Ringing...");
	if (value === "In Progress" && props.state.transferring) return __("Transferring to {0}...", [props.state.transferring]);
	if (value === "In Progress") return props.state.held ? __("On hold") : "";
	return __("Calling...");
});

const callLength = computed(() => {
	const { connectedAt, endedAt } = props.state;
	const seconds = connectedAt && endedAt ? Math.round((endedAt - connectedAt) / 1000) : 0;
	const minutes = Math.floor(seconds / 60);
	return minutes ? __("{0} min {1} s", [minutes, seconds % 60]) : __("{0} s", [seconds]);
});

// The keypad and transfer need a live call; the task form stays open for the after-call screen.
watch(connected, (isConnected) => {
	if (!isConnected && panel.value !== "task") panel.value = null;
});

const timer = computed(() => {
	if (!connected.value || !props.state.connectedAt || props.state.held || props.state.transferring) return "";
	const seconds = Math.max(0, Math.floor((now.value - props.state.connectedAt) / 1000));
	return `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
});

// Dragging by the top of the card, kept inside the window.
const drag = reactive({ left: null, top: null });
const position = computed(() => (drag.left === null ? {} : { left: `${drag.left}px`, top: `${drag.top}px`, right: "auto", bottom: "auto" }));

function startDrag(event) {
	if (event.target.closest("button")) return;
	const card = event.currentTarget.parentElement.getBoundingClientRect();
	const offsetX = event.clientX - card.left;
	const offsetY = event.clientY - card.top;
	const move = (moveEvent) => {
		drag.left = Math.min(Math.max(0, moveEvent.clientX - offsetX), window.innerWidth - card.width);
		drag.top = Math.min(Math.max(0, moveEvent.clientY - offsetY), window.innerHeight - card.height);
	};
	const stop = () => {
		window.removeEventListener("pointermove", move);
		window.removeEventListener("pointerup", stop);
	};
	window.addEventListener("pointermove", move);
	window.addEventListener("pointerup", stop);
}
</script>

<style>
/* The card sits above Frappe's dialogs (2000) so Accept is never covered. Frappe's alerts
   (1050) must still show above the card, as the phone's own messages appear there. */
#alert-container {
	z-index: 2020;
}
</style>

<style scoped>
.freepbx-phone {
	position: fixed;
	right: 16px;
	bottom: calc(16px + env(safe-area-inset-bottom, 0px));
	z-index: 2010;
	background: var(--gray-900);
	color: var(--gray-100);
	border: 1px solid var(--gray-700);
	border-radius: var(--border-radius-lg);
	box-shadow: var(--shadow-2xl);
	user-select: none;
}
.freepbx-phone :deep(svg) {
	width: 16px;
	height: 16px;
}
.freepbx-phone--pill {
	display: flex;
	align-items: center;
	gap: 10px;
	max-width: calc(100% - 32px);
	padding: 6px 8px 6px 10px;
	cursor: pointer;
	font-size: var(--text-base);
}
.freepbx-phone__pill-name {
	max-width: 140px;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-weight: 500;
}
.freepbx-phone--popup {
	display: flex;
	flex-direction: column;
	width: 280px;
	padding: 16px;
}
.freepbx-phone__drag {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 4px;
	cursor: move;
	text-align: center;
}
.freepbx-phone__window-buttons {
	display: flex;
	gap: 6px;
	align-self: flex-end;
	margin-bottom: 4px;
}
.freepbx-phone__window-buttons button {
	display: grid;
	place-items: center;
	padding: 2px;
	border: 0;
	background: none;
	color: var(--gray-400);
}
.freepbx-phone__avatar {
	position: relative;
	display: grid;
	place-items: center;
	width: 96px;
	height: 96px;
	margin-bottom: 8px;
	border-radius: 50%;
	background: var(--gray-800);
	color: var(--gray-400);
}
.freepbx-phone__avatar :deep(svg) {
	width: 40px;
	height: 40px;
}
.freepbx-phone__avatar--small {
	width: 20px;
	height: 20px;
	margin: 0;
}
.freepbx-phone__avatar--small :deep(svg) {
	width: 12px;
	height: 12px;
}
.freepbx-phone__avatar--ringing::before,
.freepbx-phone__avatar--ringing::after {
	content: "";
	position: absolute;
	inset: -10px;
	border: 1px solid var(--green-500);
	border-radius: 50%;
	animation: freepbx-pulse 1s linear infinite;
}
.freepbx-phone__avatar--ringing::after {
	animation-delay: 0.3s;
}
.freepbx-phone__name {
	font-size: var(--text-2xl);
	font-weight: 500;
	line-height: 1.2;
	overflow-wrap: anywhere;
}
.freepbx-phone__party {
	color: var(--gray-300);
	font-size: var(--text-sm);
	overflow-wrap: anywhere;
}
.freepbx-phone__number {
	color: var(--gray-500);
	font-size: var(--text-sm);
}
.freepbx-phone__status {
	margin: 4px 0;
	min-height: 1.4em;
	font-variant-numeric: tabular-nums;
}
.freepbx-phone__timer {
	min-width: 40px;
	text-align: center;
	font-variant-numeric: tabular-nums;
}
.freepbx-phone__ended {
	color: var(--red-400);
	animation: freepbx-blink 1s ease-in-out 6;
}
.freepbx-phone__controls {
	display: flex;
	justify-content: center;
	gap: 6px;
	margin-top: 8px;
}
.freepbx-phone__round {
	display: grid;
	place-items: center;
	width: 36px;
	height: 36px;
	padding: 0;
	border: 0;
	border-radius: 50%;
	background: var(--gray-700);
	color: var(--gray-50);
}
.freepbx-phone__round--small {
	width: 24px;
	height: 24px;
}
.freepbx-phone__round--small :deep(svg) {
	width: 12px;
	height: 12px;
}
.freepbx-phone__text-button {
	display: inline-flex;
	align-items: center;
	gap: 6px;
	padding: 6px 12px;
	border: 0;
	border-radius: var(--border-radius-md);
	color: var(--gray-50);
	font-weight: 500;
}
.freepbx-phone__text-button span {
	display: inline-grid;
}
.freepbx-phone__green {
	background: var(--green-600);
	color: var(--gray-50);
}
.freepbx-phone__red {
	background: var(--red-600);
	color: var(--gray-50);
}
.freepbx-phone__hang-up-icon :deep(svg),
.freepbx-phone__hang-up-icon:deep(svg) {
	transform: rotate(135deg);
}
.freepbx-phone--held .freepbx-phone__drag {
	margin: -16px -16px 0;
	padding: 16px;
	border-radius: var(--border-radius-lg) var(--border-radius-lg) 0 0;
	background: var(--amber-500);
	color: var(--gray-900);
}
.freepbx-phone--held .freepbx-phone__party,
.freepbx-phone--held .freepbx-phone__number,
.freepbx-phone--held .freepbx-phone__window-buttons button {
	color: var(--gray-800);
}
.freepbx-phone__amber {
	background: var(--amber-500);
	color: var(--gray-900);
}
.freepbx-phone__pressed {
	background: var(--gray-500);
}
.freepbx-phone__transfer {
	display: flex;
	flex-direction: column;
	gap: 6px;
	margin-top: 12px;
	max-height: 260px;
	overflow-y: auto;
}
.freepbx-phone__segment {
	display: flex;
	overflow: hidden;
	border: 1px solid var(--gray-700);
	border-radius: var(--border-radius-md);
}
.freepbx-phone__segment button {
	flex: 1;
	padding: 4px;
	border: 0;
	background: var(--gray-800);
	color: var(--gray-300);
}
.freepbx-phone__segment button[aria-pressed="true"] {
	background: var(--gray-100);
	color: var(--gray-900);
}
.freepbx-phone__consult {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 8px;
	text-align: center;
}
.freepbx-phone__consult .freepbx-phone__row button {
	flex: 1;
	justify-content: center;
	padding: 6px 8px;
	white-space: nowrap;
}
.freepbx-phone__consult p {
	margin: 0;
	color: var(--gray-300);
	font-size: var(--text-sm);
}
.freepbx-phone__text-button:disabled {
	opacity: 0.5;
}
.freepbx-phone__hint {
	margin: 0;
	color: var(--gray-400);
	font-size: var(--text-xs);
}
.freepbx-phone__target {
	display: flex;
	justify-content: space-between;
	align-items: center;
	gap: 8px;
	padding: 6px 10px;
	border: 1px solid var(--gray-700);
	border-radius: var(--border-radius-md);
	background: var(--gray-800);
	color: var(--gray-100);
	text-align: left;
}
.freepbx-phone__target small {
	color: var(--gray-400);
	white-space: nowrap;
}
.freepbx-phone__target:hover {
	border-color: var(--gray-500);
}
.freepbx-phone__keypad {
	display: grid;
	grid-template-columns: repeat(3, 1fr);
	gap: 6px;
	margin-top: 12px;
}
.freepbx-phone__label {
	margin-bottom: -4px;
	color: var(--gray-400);
	font-size: var(--text-xs);
	font-weight: 500;
}
.freepbx-phone__keypad .freepbx-phone__key--pressed {
	background: var(--gray-600);
}
.freepbx-phone__keypad button {
	padding: 6px 0;
	border: 0;
	border-radius: var(--border-radius-md);
	background: var(--gray-800);
	color: var(--gray-100);
	font-size: var(--text-lg);
	font-variant-numeric: tabular-nums;
}
.freepbx-phone__wrap-up {
	display: flex;
	flex-direction: column;
	gap: 8px;
	margin-top: 12px;
}
.freepbx-phone__date :deep(.form-group) {
	margin: 0;
}
/* The due date input is made by Desk, outside this component, so it needs :deep. */
.freepbx-phone__field,
.freepbx-phone__date :deep(.form-control) {
	width: 100%;
	padding: 6px 8px;
	border: 1px solid var(--gray-700);
	border-radius: var(--border-radius-md);
	background: var(--gray-800);
	color: var(--gray-100);
	font-size: var(--text-sm);
	user-select: text;
	resize: vertical;
}
.freepbx-phone__field::placeholder,
.freepbx-phone__date :deep(.form-control::placeholder) {
	color: var(--gray-500);
}
.freepbx-phone__classify {
	display: flex;
	flex-direction: column;
	gap: 6px;
	padding: 10px;
	border: 1px solid var(--gray-700);
	border-radius: var(--border-radius-md);
}
.freepbx-phone__classify p {
	margin: 0;
}
.freepbx-phone__classify-title {
	color: var(--gray-100);
	font-size: var(--text-sm);
	font-weight: 600;
}
.freepbx-phone__classify-hint {
	color: var(--gray-400);
	font-size: var(--text-xs);
	overflow-wrap: anywhere;
}
.freepbx-phone__choices {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 6px;
}
.freepbx-phone__task {
	display: flex;
	flex-direction: column;
	gap: 8px;
}
.freepbx-phone__row {
	display: flex;
	justify-content: flex-end;
	gap: 8px;
}
.freepbx-phone__secondary {
	justify-content: center;
	background: var(--gray-700);
}
.freepbx-phone__primary {
	justify-content: center;
	background: var(--gray-100);
	color: var(--gray-900);
}
.freepbx-phone__warning {
	margin: 10px 0 0;
	color: var(--red-300);
	font-size: var(--text-xs);
	text-align: center;
}
@keyframes freepbx-pulse {
	0% {
		transform: scale(0.5);
		opacity: 0;
	}
	50% {
		transform: scale(1);
		opacity: 1;
	}
	100% {
		transform: scale(1.3);
		opacity: 0;
	}
}
@keyframes freepbx-blink {
	50% {
		opacity: 0;
	}
}
@media (prefers-reduced-motion: reduce) {
	.freepbx-phone * {
		animation: none !important;
	}
}
</style>
