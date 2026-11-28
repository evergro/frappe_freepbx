// The user must have an enabled FreePBX Telephony Agent. FREEPBX_E2E_CUSTOMER names a Customer
// whose primary contact has a mobile number that is safe to ring.
const { expect, test } = require("@playwright/test");
const { logIn, needsLogin, needsPbx } = require("./helpers");

const customer = process.env.FREEPBX_E2E_CUSTOMER;

test.describe("click to call a customer", () => {
	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		test.skip(!customer, "Set FREEPBX_E2E_CUSTOMER");
		await logIn(page);
		await page.goto(`/app/customer/${encodeURIComponent(customer)}`);
		await page.getByRole("tab", { name: "Address & Contact" }).click();
	});

	test("shows a call icon next to the mobile number", async ({ page }) => {
		await expect(page.locator('[data-fieldname="mobile_no"] .phone-btn')).toBeVisible();
	});

	test("opens the softphone with the customer's name", async ({ page }) => {
		needsPbx(test);
		await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);
		await page.locator('[data-fieldname="mobile_no"] .phone-btn').click();
		await page.getByRole("button", { name: "Call", exact: true }).click();

		const card = page.getByRole("region", { name: "Softphone" });
		await expect(card.locator("strong")).toHaveText(customer);
		await expect(card).toContainText("Matched on the last 9 digits");
		await card.getByRole("button", { name: "Hang up" }).click();
	});
});
