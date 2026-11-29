// The navbar phone panel: Away dials the DND on code and the dot turns amber, Available turns
// it back. Leaves the user Available. Needs the PBX, see README.md.
const { expect, test } = require("@playwright/test");
const { logIn, needsLogin, needsPbx } = require("./helpers");

test("switching to Away turns the dot amber, and Available turns it green", async ({ page }) => {
	needsLogin(test);
	needsPbx(test);
	await logIn(page);
	await page.goto("/app");
	await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);
	// The first connection after a login dials the DND off code; let it finish first.
	await expect.poll(() => page.evaluate(() => window.freepbx.softphone.state.availabilityPending), { timeout: 20000 }).toBe(false);

	const dot = page.getByTestId("phone-dot");
	await expect(dot).toHaveClass(/freepbx-nav__dot--green/);
	await page.getByRole("button", { name: "Open phone panel" }).click();
	const panel = page.getByRole("dialog", { name: "Phone" });
	await panel.getByRole("button", { name: "Away" }).click();
	await expect(dot).toHaveClass(/freepbx-nav__dot--amber/, { timeout: 20000 });
	await expect(panel).toContainText("· Away");

	await panel.getByRole("button", { name: "Available" }).click();
	await expect(dot).toHaveClass(/freepbx-nav__dot--green/, { timeout: 20000 });
});
