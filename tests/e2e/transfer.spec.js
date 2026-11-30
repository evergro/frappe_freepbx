// The user calls the outside number (FREEPBX_E2E_OUTSIDE_NUMBER, answered by a person), blind-transfers the call to the
// caller extension, and the caller extension answers it. The test adds a ring group row for that extension to FreePBX
// Settings and removes it after. See README.md.
const { expect, test } = require("@playwright/test");
const { answerAtFarEnd, hangUpFarEnd, openFarEnd } = require("./far_end");
const { addTransferTarget, deleteCalls, getCallName, getOutsideNumber, logIn, needsLogin, needsOutsideNumber, needsPbx, removeTransferTarget } = require("./helpers");

const TARGET_LABEL = "Test desk (test)";

test.describe("transfer", () => {
	let callNames = [];

	test.afterEach(() => {
		deleteCalls(callNames);
		callNames = [];
		removeTransferTarget(TARGET_LABEL);
	});

	test("blind transfer passes the call on and ends our call", async ({ page, context }) => {
		needsLogin(test);
		needsPbx(test);
		needsOutsideNumber(test);
		test.skip(!process.env.FREEPBX_E2E_CALLER_EXTENSION, "Set the caller extension");
		addTransferTarget(TARGET_LABEL, process.env.FREEPBX_E2E_CALLER_EXTENSION);
		await logIn(page);
		await page.goto("/app");
		await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);

		const farEnd = await openFarEnd(context);
		await answerAtFarEnd(farEnd);
		await page.evaluate((number) => window.freepbx.softphone.call(number), getOutsideNumber());
		const card = page.getByRole("region", { name: "Softphone" });
		callNames.push(await getCallName(page));
		await card.getByRole("button", { name: "Transfer" }).click({ timeout: 60000 });
		await card.getByRole("button", { name: TARGET_LABEL }).click();

		await expect(card).toContainText("Call ended ·", { timeout: 15000 });
		await expect(card.getByRole("textbox", { name: "Notes" })).toHaveValue(`Transferred to ${TARGET_LABEL}.`);
		await expect.poll(() => farEnd.evaluate(() => window.farCall?.state), { timeout: 15000 }).toBe("Established");
		await hangUpFarEnd(farEnd);
	});
});
