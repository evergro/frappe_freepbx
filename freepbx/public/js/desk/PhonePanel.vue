<template>
	<button
		ref="toggleButton"
		class="btn-reset nav-link text-muted freepbx-nav__button"
		:title="dotLabel"
		:aria-label="__('Open phone panel')"
		:aria-expanded="open"
		aria-haspopup="dialog"
		@click="toggleOpen"
	>
		<svg v-if="useDeskIcon" class="es-icon icon-sm"><use href="#es-line-call" /></svg>
		<span v-else class="freepbx-nav__icon" v-html="icons.phone" />
		<span class="freepbx-nav__dot" :class="'freepbx-nav__dot--' + dot" data-testid="phone-dot" />
	</button>

	<div v-if="open" ref="panel" class="freepbx-panel" role="dialog" :aria-label="__('Phone')" @keydown.esc="close">
		<header class="freepbx-panel__header">
			<h3>{{ __("Phone") }}</h3>
			<small>{{ dotLabel }}</small>
		</header>

		<div class="freepbx-panel__availability" role="group" :aria-label="__('Availability')">
			<button
				v-for="status in statuses"
				:key="status"
				type="button"
				:aria-pressed="state.availability === status"
				:disabled="!canChangeAvailability"
				@click="phone.setAvailability(status)"
			>
				{{ __(status) }}
			</button>
		</div>
		<p class="freepbx-panel__muted freepbx-panel__hint">
			{{ state.availabilityPending ? __("Telling the PBX...") : __("Away stops calls ringing here and on your desk phone.") }}
		</p>

		<form class="freepbx-panel__dial" @submit.prevent="dial">
			<input
				ref="numberInput"
				v-model="number"
				class="form-control"
				type="tel"
				autocomplete="off"
				:placeholder="__('Number or extension')"
				:aria-label="__('Number to call')"
			/>
			<div class="freepbx-panel__keypad" role="group" :aria-label="__('Dial pad')">
				<button v-for="key in keys" :key="key" type="button" @click="pressKey(key)">{{ key }}</button>
			</div>
			<button type="submit" class="btn btn-primary btn-sm freepbx-panel__call" :disabled="!canDial">
				<span v-html="icons.phone" />{{ __("Call") }}
			</button>
		</form>

		<section class="freepbx-panel__recent" :aria-label="__('Recent calls')">
			<h4>{{ __("Recent calls") }}</h4>
			<p v-if="recent.loading && !recent.calls.length" class="freepbx-panel__muted">{{ __("Loading...") }}</p>
			<p v-else-if="!recent.calls.length" class="freepbx-panel__muted">{{ __("No calls yet.") }}</p>
			<div v-for="call in recent.calls" :key="call.name" class="freepbx-panel__call-row">
				<span
					class="freepbx-panel__direction"
					:class="{ 'freepbx-panel__direction--missed': isMissed(call), 'freepbx-panel__direction--in': call.direction === 'Incoming' && !isMissed(call) }"
					:title="__(call.direction)"
					v-html="call.direction === 'Incoming' ? icons.incoming : icons.outgoing"
				/>
				<button class="btn-reset freepbx-panel__call-name" :title="__('Open the call log')" @click="openCall(call)">
					<span>{{ call.title || call.number }}</span>
					<small>
						{{ isMissed(call) ? __("Missed") : formatDate(call.start_time) }}
						<span v-if="call.needs_outcome" class="freepbx-panel__no-outcome">· {{ __("No outcome") }}</span>
					</small>
				</button>
				<button
					class="btn-reset freepbx-panel__call-back"
					:title="__('Call {0}', [call.number])"
					:aria-label="__('Call {0}', [call.number])"
					:disabled="!canDial"
					@click="callNumber(call.number)"
					v-html="icons.phone"
				/>
			</div>
		</section>
	</div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from "vue";
import { getPhoneDot } from "../softphone/availability";
import { playKeyTone } from "../softphone/tones";
import { icons } from "./icons";

// The page says how to open a recent call and how to show its date: Desk opens the call's form,
// /crm opens CRM's Call Logs page (spec 008 decision 10). Desk has its own icon sprite.
const props = defineProps({
	phone: Object,
	state: Object,
	openCall: Function,
	formatDate: Function,
	useDeskIcon: Boolean,
});

const open = ref(false);
const number = ref("");
const toggleButton = ref(null);
const panel = ref(null);
const numberInput = ref(null);
const recent = reactive({ loading: false, calls: [] });
const statuses = ["Available", "Away"];
const keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "0", "#"];

const dot = computed(() => getPhoneDot(props.state));
const dotLabel = computed(() => {
	if (props.state.otherTab) return __("Phone is open in another tab");
	if (!props.state.registered) return __("Not connected");
	const extension = props.phone.config?.extension;
	return __("Ext {0} · {1}", [extension, __(props.state.availability)]);
});
const canDial = computed(() => dot.value !== "grey" && props.state.phase === "idle");
const canChangeAvailability = computed(() => canDial.value && !props.state.availabilityPending);

function toggleOpen() {
	open.value ? close() : show();
}

async function show() {
	open.value = true;
	loadRecentCalls();
	await nextTick();
	numberInput.value?.focus();
}

function close() {
	open.value = false;
}

async function loadRecentCalls() {
	recent.loading = true;
	try {
		recent.calls = await props.phone.api.getRecentCalls(5);
	} finally {
		recent.loading = false;
	}
}

function pressKey(key) {
	number.value += key;
	playKeyTone(key);
	numberInput.value?.focus();
}

function dial() {
	if (callNumber(number.value.trim())) number.value = "";
}

function callNumber(value) {
	if (!value || !canDial.value) return false;
	close();
	props.phone.call(value);
	return true;
}

function openCall(call) {
	close();
	props.openCall(call);
}

function isMissed(call) {
	return call.direction === "Incoming" && call.status !== "Completed" && call.status !== "In Progress";
}

// A call that ends while the panel is open shows up in the list.
watch(
	() => props.state.phase,
	(phase) => phase === "idle" && open.value && loadRecentCalls(),
);

function onPointerDown(event) {
	if (!open.value || panel.value?.contains(event.target) || toggleButton.value?.contains(event.target)) return;
	close();
}
document.addEventListener("pointerdown", onPointerDown, true);
onBeforeUnmount(() => document.removeEventListener("pointerdown", onPointerDown, true));
</script>

<style scoped>
.freepbx-nav__button {
	position: relative;
}
.freepbx-nav__dot {
	position: absolute;
	top: 4px;
	right: 2px;
	width: 9px;
	height: 9px;
	border: 2px solid var(--navbar-bg, var(--fg-color));
	border-radius: 50%;
	background: var(--gray-400);
}
.freepbx-nav__dot--green {
	background: var(--green-500);
}
.freepbx-nav__dot--amber {
	background: var(--amber-500);
}
.freepbx-panel {
	position: absolute;
	top: calc(100% + 4px);
	right: 0;
	z-index: 1030;
	width: 300px;
	padding: 12px;
	border: 1px solid var(--border-color);
	border-radius: var(--border-radius-lg);
	background: var(--fg-color);
	box-shadow: var(--shadow-lg);
	color: var(--text-color);
}
.freepbx-panel :deep(svg) {
	width: 14px;
	height: 14px;
}
.freepbx-panel__header {
	display: flex;
	justify-content: space-between;
	align-items: baseline;
	gap: 8px;
	margin-bottom: 10px;
}
.freepbx-panel__header h3 {
	margin: 0;
	font-size: var(--text-lg);
	font-weight: 600;
}
.freepbx-panel__header small,
.freepbx-panel__muted {
	color: var(--text-muted);
	font-size: var(--text-sm);
}
.freepbx-panel__availability {
	display: flex;
	overflow: hidden;
	border: 1px solid var(--border-color);
	border-radius: var(--border-radius-md);
}
.freepbx-panel__availability button {
	flex: 1;
	padding: 5px;
	border: 0;
	background: var(--control-bg);
	color: var(--text-color);
	font-weight: 500;
}
.freepbx-panel__availability button[aria-pressed="true"] {
	background: var(--green-600);
	color: var(--gray-50);
}
.freepbx-panel__availability button[aria-pressed="true"]:last-child {
	background: var(--amber-500);
	color: var(--gray-900);
}
.freepbx-panel__availability button:disabled {
	cursor: not-allowed;
	opacity: 0.6;
}
.freepbx-panel__hint {
	margin: 6px 0 10px;
	font-size: var(--text-xs);
}
.freepbx-panel__dial {
	display: flex;
	flex-direction: column;
	gap: 6px;
}
.freepbx-panel__keypad {
	display: grid;
	grid-template-columns: repeat(3, 1fr);
	gap: 4px;
}
.freepbx-panel__keypad button {
	padding: 4px 0;
	border: 1px solid var(--border-color);
	border-radius: var(--border-radius-md);
	background: var(--control-bg);
	color: var(--text-color);
	font-size: var(--text-md);
	font-variant-numeric: tabular-nums;
}
.freepbx-panel__call {
	display: inline-flex;
	justify-content: center;
	align-items: center;
	gap: 6px;
}
.freepbx-panel__recent {
	margin-top: 12px;
	padding-top: 8px;
	border-top: 1px solid var(--border-color);
}
.freepbx-panel__recent h4 {
	margin: 0 0 4px;
	color: var(--text-muted);
	font-size: var(--text-xs);
	font-weight: 600;
	text-transform: uppercase;
}
.freepbx-panel__muted {
	margin: 4px 0;
}
.freepbx-panel__call-row {
	display: flex;
	align-items: center;
	gap: 8px;
	padding: 6px 0;
	border-top: 1px solid var(--border-color);
}
.freepbx-panel__call-row:first-of-type {
	border-top: 0;
}
.freepbx-panel__direction {
	display: grid;
	color: var(--text-muted);
}
.freepbx-panel__direction--in {
	color: var(--green-600);
}
.freepbx-panel__direction--missed {
	color: var(--red-500);
}
.freepbx-panel__call-name {
	display: flex;
	flex: 1;
	flex-direction: column;
	min-width: 0;
	text-align: left;
}
.freepbx-panel__call-name span {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-size: var(--text-base);
}
.freepbx-panel__call-name small {
	color: var(--text-muted);
	font-size: var(--text-xs);
}
.freepbx-panel__no-outcome {
	color: var(--orange-600, var(--text-muted));
	font-weight: 500;
}
.freepbx-panel__call-back {
	display: grid;
	place-items: center;
	width: 28px;
	height: 28px;
	border-radius: 50%;
	color: var(--text-muted);
}
.freepbx-panel__call-back:hover:not(:disabled) {
	background: var(--control-bg);
	color: var(--green-600);
}
.freepbx-panel__call-back:disabled {
	opacity: 0.4;
}
@media (max-width: 575px) {
	.freepbx-panel {
		position: fixed;
		top: var(--navbar-height, 48px);
		right: 8px;
		left: 8px;
		width: auto;
	}
}
</style>
