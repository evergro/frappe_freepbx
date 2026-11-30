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

// The one outside number a test may dial: the owner's business line, which he answers. Tests never dial any other outside number.
// Tests that only show data use a made up number. Only tests that call `needsOutsideNumber` may dial.
const MADE_UP_OUTSIDE_NUMBER = "0115550123";

function getOutsideNumber() {
	return process.env.FREEPBX_E2E_OUTSIDE_NUMBER || MADE_UP_OUTSIDE_NUMBER;
}

function needsOutsideNumber(test) {
	test.skip(!process.env.FREEPBX_E2E_OUTSIDE_NUMBER, "Set FREEPBX_E2E_OUTSIDE_NUMBER to a number that is safe to call");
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
	return execFileSync("bench", args, { cwd: bench, stdio: "pipe" }).toString();
}

// A Customer or Supplier ending in "(test)" whose primary mobile is `number`, the outside number by default. Returns its name.
function makeParty(doctype, number = getOutsideNumber()) {
	// bench execute prints the return value as the last line of JSON
	const lines = runAsAdministrator("make_party", { doctype, number }).trim().split("\n");
	return JSON.parse(lines.pop());
}

function deleteParty(doctype, name) {
	if (name) runAsAdministrator("delete_party", { doctype, name });
}

function addTransferTarget(label, number) {
	runAsAdministrator("add_transfer_target", { label, number });
}

function removeTransferTarget(label) {
	runAsAdministrator("remove_transfer_target", { label });
}

// The Call Log the softphone made for its latest call, so the test can delete that one and no other
function getCallName(page) {
	return page.evaluate(() => window.freepbx.softphone.callName);
}

function deleteCalls(names) {
	if (names.length) runAsAdministrator("delete_calls", { names });
}

// A number a test classified, with the record it made and every call from the number
function deleteClassification(key) {
	if (key) runAsAdministrator("delete_classification", { key });
}

module.exports = {
	addTransferTarget,
	deleteCalls,
	deleteClassification,
	deleteParty,
	getCallName,
	getOutsideNumber,
	logIn,
	makeParty,
	needsLogin,
	needsOutsideNumber,
	needsPbx,
	removeTransferTarget,
};
