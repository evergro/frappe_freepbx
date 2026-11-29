// The far end calls the logged-in user, who blind-transfers it to FREEPBX_E2E_TRANSFER_TARGET,
// a ring group label or colleague name from the Transfer list. See README.md.
const { expect, test } = require("@playwright/test");
const { callFrom, hangUpFarEnd, openFarEnd } = require("./far_end");
const { logIn, needsLogin, needsPbx } = require("./helpers");

const extension = process.env.FREEPBX_E2E_EXTENSION;
const target = process.env.FREEPBX_E2E_TRANSFER_TARGET;

test("blind transfer passes the caller on and ends our call", async ({ page, context }) => {
	needsLogin(test);
	needsPbx(test);
	test.skip(!extension || !process.env.FREEPBX_E2E_CALLER_EXTENSION || !target, "Set the extensions and the transfer target");
	await logIn(page);
	await page.goto("/app");
	await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);

	const farEnd = await openFarEnd(context);
	await callFrom(farEnd, extension);
	const card = page.getByRole("region", { name: "Softphone" });
	await card.getByRole("button", { name: "Accept" }).click();
	await card.getByRole("button", { name: "Transfer" }).click();
	await card.getByRole("button", { name: target }).click();

	await expect(card).toContainText("Call ended ·", { timeout: 15000 });
	await expect(card.getByRole("textbox", { name: "Notes" })).toHaveValue(`Transferred to ${target}.`);
	expect(await farEnd.evaluate(() => window.farCall.state)).toBe("Established");
	await hangUpFarEnd(farEnd);
});
