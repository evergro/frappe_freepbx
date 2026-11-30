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
function runAsAdministrator(method, kwargs) {
	const bench = process.env.FREEPBX_E2E_BENCH || `${process.env.HOME}/frappe-bench`;
	const site = process.env.FREEPBX_E2E_SITE || "evergro.local";
	const args = ["--site", site, "execute", `freepbx.tests.e2e_cleanup.${method}`, "--kwargs", JSON.stringify(kwargs)];
	execFileSync("bench", args, { cwd: bench, stdio: "pipe" });
}

function deleteCalls(names) {
	if (names.length) runAsAdministrator("delete_calls", { names });
}

// A number a test classified, with the record it made and every call from the number
function deleteClassification(key) {
	if (key) runAsAdministrator("delete_classification", { key });
}

module.exports = { deleteCalls, deleteClassification, logIn, needsLogin, needsPbx };
