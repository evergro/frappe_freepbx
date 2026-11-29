// The Calls tab on Customer, Supplier, Lead and Contact (spec 003): every call linked to the
// record or its contacts, newest first, with call back. The tab keeps its place in the URL as #calls.
(() => {
	// Frappe runs this file once per doctype that lists it, so register only the first time.
	if (window.freepbx_calls_tab_ready) return;
	window.freepbx_calls_tab_ready = true;

	const TAB = "custom_calls_tab";
	const HASH = "#calls";
	const PAGE = 20;
	const ARROW_IN = '<path d="M7 7l10 10M17 9v8H9"/>';
	const ARROW_OUT = '<path d="M7 17L17 7M9 7h8v8"/>';
	const ANSWERED = ["In Progress", "Completed"];

	const handlers = {
		refresh(frm) {
			const tab = frm.layout.tabs.find((item) => item.df.fieldname === TAB);
			if (!tab || frm.is_new()) return;
			keepTabInUrl(frm, tab);
			loadCalls(frm, 0);
		},
	};
	["Customer", "Supplier", "Lead", "Contact"].forEach((doctype) => frappe.ui.form.on(doctype, handlers));

	function keepTabInUrl(frm, tab) {
		if (window.location.hash === HASH) tab.set_active();
		if (frm.__freepbx_tab_listener) return;
		frm.__freepbx_tab_listener = true;
		const update = () => {
			const onCalls = tab.is_active();
			if (onCalls && window.location.hash !== HASH) history.replaceState(null, "", HASH);
			if (!onCalls && window.location.hash === HASH) history.replaceState(null, "", window.location.pathname);
		};
		frm.layout.tabs.forEach((item) => item.tab_link.find(".nav-link").on("shown.bs.tab", update));
	}

	async function loadCalls(frm, start) {
		const wrapper = frm.get_field("custom_calls_html").$wrapper;
		const { message: calls } = await frappe.call({
			method: "freepbx.api.call_log.get_calls",
			args: { doctype: frm.doctype, name: frm.docname, limit: PAGE, start },
			type: "GET",
		});
		if (start === 0) wrapper.html(`<div class="freepbx-calls"></div>`);
		const list = wrapper.find(".freepbx-calls");
		list.find(".freepbx-calls__more, .freepbx-calls__empty").remove();
		if (!calls.length && start === 0) {
			list.append(`<p class="freepbx-calls__empty">${__("No calls yet.")}</p>`);
			return;
		}
		calls.forEach((call) => list.append(renderRow(call)));
		if (calls.length === PAGE) {
			$(`<button class="btn btn-default btn-sm freepbx-calls__more">${__("Load more")}</button>`)
				.appendTo(list)
				.on("click", () => loadCalls(frm, start + PAGE));
		}
	}

	function renderRow(call) {
		const incoming = call.type === "Incoming";
		const answered = ANSWERED.includes(call.status);
		const missed = incoming && !answered;
		const other = incoming ? call.from : call.to;
		const kind = missed ? "missed" : incoming ? "in" : "out";
		const row = $(`
			<div class="freepbx-calls__row">
				<svg class="freepbx-calls__icon freepbx-calls__icon--${kind}" viewBox="0 0 24 24" aria-hidden="true">
					${incoming ? ARROW_IN : ARROW_OUT}
				</svg>
				<div>
					<div>${escape(getSummary(call, incoming, answered, missed))}</div>
					<small>${escape(other || "")}</small>
				</div>
				<div class="freepbx-calls__who">
					<div>${escape(call.user_name || "")}</div>
					<small>${escape(call.start_time ? frappe.datetime.str_to_user(call.start_time) : "")}</small>
				</div>
				<small class="freepbx-calls__outcome">${escape(call.type_of_call || "")}</small>
				<div class="freepbx-calls__action"></div>
			</div>`);
		if (frappe.phone_call.handler && other) {
			$(`<button class="btn btn-xs btn-default">${__("Call back")}</button>`)
				.appendTo(row.find(".freepbx-calls__action"))
				.on("click", () => frappe.phone_call.handler(other));
		}
		return row;
	}

	function getSummary(call, incoming, answered, missed) {
		if (missed) return __("Missed");
		const direction = incoming ? __("Incoming") : __("Outgoing");
		if (!answered) return `${direction} · ${__(call.status)}`;
		return `${direction} · ${formatDuration(call.duration)}`;
	}

	function formatDuration(seconds) {
		seconds = Math.round(seconds || 0);
		const minutes = Math.floor(seconds / 60);
		return minutes ? __("{0} min {1} s", [minutes, seconds % 60]) : __("{0} s", [seconds]);
	}

	function escape(value) {
		return frappe.utils.escape_html(String(value));
	}

	if (!document.getElementById("freepbx-calls-style")) {
		$(`<style id="freepbx-calls-style">
			.freepbx-calls__row { display: grid; grid-template-columns: 24px minmax(0, 1.2fr) minmax(0, 1fr) minmax(0, 10rem) 5.5rem; gap: 12px; align-items: center; padding: 10px 0; border-top: 1px solid var(--border-color); }
			.freepbx-calls__row:first-child { border-top: 0; }
			.freepbx-calls small { color: var(--text-muted); }
			.freepbx-calls__icon { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
			.freepbx-calls__icon--in { color: var(--green-500); }
			.freepbx-calls__icon--out { color: var(--blue-500); }
			.freepbx-calls__icon--missed { color: var(--red-500); }
			.freepbx-calls__outcome { text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
			.freepbx-calls__action { text-align: right; }
			.freepbx-calls__more { margin-top: 12px; }
			.freepbx-calls__empty { color: var(--text-muted); margin: 0; }
			@media (max-width: 760px) {
				.freepbx-calls__row { grid-template-columns: 24px minmax(0, 1fr) 5.5rem; }
				.freepbx-calls__who, .freepbx-calls__outcome { display: none; }
			}
		</style>`).appendTo(document.head);
	}
})();
