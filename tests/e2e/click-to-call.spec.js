// The user must have an enabled FreePBX Telephony Agent. The tests make a Customer "(test)" whose mobile is
// FREEPBX_E2E_OUTSIDE_NUMBER, and delete it and its calls after.
const { expect, test } = require("@playwright/test");
const { deleteCalls, deleteParty, getCallName, logIn, makeParty, needsLogin, needsOutsideNumber, needsPbx } = require("./helpers");

test.describe("click to call a customer", () => {
	let customer;
	let callNames = [];

	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		customer = makeParty("Customer");
		await logIn(page);
		await page.goto(`/app/customer/${encodeURIComponent(customer)}`);
		await page.getByRole("tab", { name: "Address & Contact" }).click();
	});

	test.afterEach(() => {
		deleteCalls(callNames);
		callNames = [];
		deleteParty("Customer", customer);
	});

	test("shows a call icon next to the mobile number", async ({ page }) => {
		await expect(page.locator('[data-fieldname="mobile_no"] .phone-btn')).toBeVisible();
	});

	test("opens the softphone with the customer's name", async ({ page }) => {
		needsOutsideNumber(test);
		needsPbx(test);
		await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);
		await page.locator('[data-fieldname="mobile_no"] .phone-btn').click();
		await page.getByRole("button", { name: "Call", exact: true }).click();

		const card = page.getByRole("region", { name: "Softphone" });
		await expect(card).toContainText(`Customer: ${customer}`);
		// The person who owns the number answers, and the call runs a few seconds so the PBX records it.
		await expect(card.getByRole("button", { name: "Transfer" })).toBeEnabled({ timeout: 60000 });
		await page.waitForTimeout(6000);
		callNames.push(await getCallName(page));
		await card.getByRole("button", { name: "Hang up" }).click();
	});
});
