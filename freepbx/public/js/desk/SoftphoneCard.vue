<template>
	<section v-if="state.phase === 'idle' && state.otherTab" class="freepbx-softphone freepbx-softphone--notice" role="region" :aria-label="__('Softphone')">
		<p>{{ __("Phone is open in another tab") }}</p>
		<button class="freepbx-softphone__answer" @click="useHere()">{{ __("Use here") }}</button>
	</section>
	<section v-else-if="state.phase !== 'idle'" class="freepbx-softphone" role="region" :aria-label="__('Softphone')">
		<header class="freepbx-softphone__header">
			<small>{{ label }}</small>
			<strong>{{ caller }}</strong>
			<small class="freepbx-softphone__timer">{{ timer }}</small>
		</header>
		<p v-if="state.match" class="freepbx-softphone__match">
			{{ __("Matched {0} on the last {1} digits of {2}.", [state.match.title, state.matchDigits, state.number]) }}
		</p>
		<div class="freepbx-softphone__body">
			<template v-if="ringing">
				<button class="freepbx-softphone__hang-up" @click="phone.decline()">{{ __("Decline") }}</button>
				<button class="freepbx-softphone__answer" @click="phone.answer()">{{ __("Answer") }}</button>
			</template>
			<button v-else-if="!ended" class="freepbx-softphone__hang-up" @click="phone.hangUp()">
				{{ __("Hang up") }}
			</button>
		</div>
	</section>
</template>

<script setup>
import { computed, onBeforeUnmount, ref } from "vue";
import { getCallerLabel } from "../softphone/caller";
import { ENDED_LABELS, isFinal } from "../softphone/status";

const props = defineProps({ phone: Object, state: Object, useHere: Function });

const now = ref(Date.now());
const ticker = setInterval(() => (now.value = Date.now()), 1000);
onBeforeUnmount(() => clearInterval(ticker));

const ended = computed(() => isFinal(props.state.status));
const ringing = computed(() => props.state.phase === "incoming" && !ended.value);
const caller = computed(() => getCallerLabel(props.state.callerName, props.state.number, props.state.match?.title));

const label = computed(() => {
	const status = props.state.status;
	if (ended.value) return __(ENDED_LABELS[status]);
	if (ringing.value) return __("Incoming call");
	if (status === "In Progress") return __("On call");
	if (status === "Ringing") return __("Ringing");
	return __("Calling");
});

const timer = computed(() => {
	if (!props.state.connectedAt) return "";
	const seconds = Math.max(0, Math.floor((now.value - props.state.connectedAt) / 1000));
	return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
});
</script>

<style scoped>
.freepbx-softphone {
	position: fixed;
	right: 16px;
	bottom: calc(16px + env(safe-area-inset-bottom, 0px));
	z-index: 1030;
	width: 340px;
	max-width: calc(100% - 32px);
	overflow: hidden;
	background: var(--card-bg);
	color: var(--text-color);
	border: 1px solid var(--border-color);
	border-radius: var(--border-radius-lg);
	box-shadow: var(--shadow-xl);
}
.freepbx-softphone__header {
	display: flex;
	flex-direction: column;
	padding: 14px 16px;
	background: var(--bg-green);
	color: var(--text-on-green);
}
.freepbx-softphone__header strong {
	font-size: var(--text-xl);
}
.freepbx-softphone__timer {
	font-variant-numeric: tabular-nums;
	min-height: 1.2em;
}
.freepbx-softphone__match {
	margin: 14px 16px 0;
	font-size: var(--text-sm);
	color: var(--text-muted);
}
.freepbx-softphone__body {
	display: flex;
	gap: 8px;
	padding: 14px 16px;
}
.freepbx-softphone__body:empty {
	display: none;
}
.freepbx-softphone--notice {
	display: flex;
	align-items: center;
	gap: 12px;
	padding: 10px 12px 10px 16px;
}
.freepbx-softphone--notice button {
	flex: none;
	padding-inline: 16px;
}
.freepbx-softphone--notice p {
	flex: 1;
	margin: 0;
	color: var(--text-muted);
}
.freepbx-softphone__answer,
.freepbx-softphone__hang-up {
	flex: 1;
	padding: 10px;
	font-weight: 600;
	border: 0;
	border-radius: var(--border-radius-md);
	background: var(--bg-red);
	color: var(--text-on-red);
}
.freepbx-softphone__answer {
	background: var(--bg-green);
	color: var(--text-on-green);
}
</style>
