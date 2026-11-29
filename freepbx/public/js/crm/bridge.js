// Points CRM's Call buttons at our phone (spec 008 decision 4). Every button calls `makeCall`
// from CRM's Pinia store `crm-global`, which runs whatever `setMakeCall` set last. CRM's own
// CallUI.vue sets its Twilio and Exotel router once the integrations load, so ours is set again
// after every `setMakeCall` that is not ours.
export const CALL_STORE = "crm-global";

export function findCallStore(app) {
	const store = app.config.globalProperties.$pinia?._s?.get(CALL_STORE);
	return store?.setMakeCall && store.$onAction ? store : null;
}

export function connectCallButtons(store, makeCall) {
	store.setMakeCall(makeCall);
	store.$onAction(({ name, args, after }) => {
		if (name === "setMakeCall" && args[0] !== makeCall) after(() => store.setMakeCall(makeCall));
	});
}
