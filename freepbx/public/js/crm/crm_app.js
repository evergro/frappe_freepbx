// CRM loads its app as a module script, which runs after ours, so we wait for it to mount.
const WAIT_MS = 20000;
const CHECK_EVERY_MS = 100;

export function waitForCrmApp() {
	return new Promise((resolve, reject) => {
		const started = Date.now();
		const check = () => {
			const app = document.querySelector("#app")?.__vue_app__;
			if (app) return resolve(app);
			if (Date.now() - started > WAIT_MS) return reject(new Error("CRM's app did not mount"));
			setTimeout(check, CHECK_EVERY_MS);
		};
		check();
	});
}
