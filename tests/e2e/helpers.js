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

module.exports = { logIn, needsLogin, needsPbx };
