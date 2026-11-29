const { execFileSync } = require("child_process");
const { expect } = require("@playwright/test");

const user = process.env.FREEPBX_E2E_USER;
const password = process.env.FREEPBX_E2E_PASSWORD;

function needsLogin(test) {
	test.skip(!user || !password, "Set FREEPBX_E2E_USER and FREEPBX_E2E_PASSWORD");
}

function needsPbx(test) {
	test.skip(!process.env.FREEPBX_E2E_WSS, "Set FREEPBX_E2E_WSS to run tests that make real calls");
}

async function logIn(page) {
	const response = await page.request.post("/api/method/login", { data: { usr: user, pwd: password } });
	expect(response.ok()).toBeTruthy();
}

// Staff can't delete call logs (spec 009), so fake calls a test made are deleted as Administrator
function deleteCalls(names) {
	if (!names.length) return;
	const bench = process.env.FREEPBX_E2E_BENCH || `${process.env.HOME}/frappe-bench`;
	const site = process.env.FREEPBX_E2E_SITE || "evergro.local";
	const args = ["--site", site, "execute", "freepbx.tests.e2e_cleanup.delete_calls", "--kwargs", JSON.stringify({ names })];
	execFileSync("bench", args, { cwd: bench, stdio: "pipe" });
}

module.exports = { deleteCalls, logIn, needsLogin, needsPbx };
