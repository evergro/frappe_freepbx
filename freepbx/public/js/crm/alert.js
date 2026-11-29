// A short message in the corner of /crm, the way Desk's show_alert does it. CRM's own toasts
// live inside its bundle, where we cannot reach them.
const SHOW_FOR_MS = 5000;
let list = null;

export function notify(message, indicator = "orange") {
	if (!list) {
		list = document.createElement("div");
		list.className = "freepbx-alerts";
		list.setAttribute("role", "status");
		document.body.appendChild(list);
	}
	const alert = document.createElement("div");
	alert.className = `freepbx-alerts__item freepbx-alerts__item--${indicator}`;
	alert.textContent = window.__ ? window.__(message) : message;
	list.appendChild(alert);
	setTimeout(() => alert.remove(), SHOW_FOR_MS);
}
