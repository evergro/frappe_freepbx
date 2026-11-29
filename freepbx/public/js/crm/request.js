// Frappe's API from /crm, which has no Desk. CRM's page puts the CSRF token on `window`.
// Nothing on /crm shows a server error for us, so the error carries Frappe's own message.
export async function request(method, args = {}, { get = false } = {}) {
	const url = `/api/method/${method}`;
	const headers = { Accept: "application/json" };
	const response = get
		? await fetch(`${url}?${new URLSearchParams(args)}`, { headers })
		: await fetch(url, {
				method: "POST",
				headers: { ...headers, "Content-Type": "application/json", "X-Frappe-CSRF-Token": window.csrf_token },
				body: JSON.stringify(args),
			});
	const data = await response.json().catch(() => ({}));
	if (!response.ok) throw new Error(getErrorMessage(data) || response.statusText);
	return data.message;
}

export function getErrorMessage(data) {
	try {
		const messages = JSON.parse(data._server_messages || "[]").map((message) => JSON.parse(message).message);
		if (messages.length) return stripTags(messages.join(" "));
	} catch {
		// Not Frappe's message format, so fall back to the exception line below.
	}
	return data.exception ? data.exception.split(": ").slice(1).join(": ") || data.exception : "";
}

function stripTags(html) {
	return html.replace(/<[^>]*>/g, "");
}
