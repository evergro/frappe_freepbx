// The server methods the phone uses. `request(method, args, { get })` is Frappe's call in Desk
// and a plain fetch on /crm, so both pages share this one list.
export function createApi(request) {
	const get = { get: true };
	return {
		getConfig: () => request("freepbx.api.softphone.get_sip_config"),
		startCall: (number, direction) => request("freepbx.api.call_log.start_call", { number, direction }),
		updateCall: (call_id, status) => request("freepbx.api.call_log.update_call", { call_id, status }),
		addTask: (call_id, title, due_date) => request("freepbx.api.call_log.add_task", { call_id, title, due_date: due_date || "" }),
		getTransferTargets: () => request("freepbx.api.softphone.get_transfer_targets", {}, get),
		setAvailability: (status) => request("freepbx.api.softphone.set_availability", { status }),
		getRecentCalls: (limit) => request("freepbx.api.call_log.get_my_recent_calls", { limit }, get),
		classifyNumber: (classification_name, classify_as, name, existing) =>
			request("freepbx.api.classification.classify_number", { classification_name, classify_as, name: name || "", existing: existing || "" }),
		findRecords: (doctype, text) => request("freepbx.api.classification.find_records", { doctype, text }, get),
		disregardNumber: (classification_name) => request("freepbx.api.classification.disregard_number", { classification_name }),
		saveWrapUp: (call_id, notes, outcome) => request("freepbx.api.call_log.save_wrap_up", { call_id, notes, outcome: outcome || "" }),
	};
}
