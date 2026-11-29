// CRM loads its app as a module script, which runs after ours, so we wait for what we need.
const WAIT_MS = 20000;
const CHECK_EVERY_MS = 100;

export function waitFor(getValue, what, waitMs = WAIT_MS) {
	return new Promise((resolve, reject) => {
		const started = Date.now();
		const check = () => {
			const value = getValue();
			if (value) return resolve(value);
			if (Date.now() - started > waitMs) return reject(new Error(`${what} did not appear`));
			setTimeout(check, CHECK_EVERY_MS);
		};
		check();
	});
}

export function waitForCrmApp() {
	return waitFor(() => document.querySelector("#app")?.__vue_app__, "CRM's app");
}
