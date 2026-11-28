// FREEPBX_E2E_SUPPLIER names a Supplier. The test adds one Call Log to it and deletes it after,
// so the user needs to create and delete Call Logs (System Manager).
const { expect, test } = require("@playwright/test");
const { logIn, needsLogin, needsPbx } = require("./helpers");

const supplier = process.env.FREEPBX_E2E_SUPPLIER;

test.describe("Calls tab on a Supplier", () => {
	let callName;

	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		test.skip(!supplier, "Set FREEPBX_E2E_SUPPLIER");
		await logIn(page);
		await page.goto("/app");
		callName = await page.evaluate(async (supplier) => {
			const call = await frappe.xcall("frappe.client.insert", {
				doc: {
					doctype: "Call Log",
					id: `e2e-${Date.now()}`,
					type: "Incoming",
					status: "No Answer",
					from: "0715550187",
					to: "9398",
					start_time: frappe.datetime.now_datetime(),
					links: [{ link_doctype: "Supplier", link_name: supplier }],
				},
			});
			return call.name;
		}, supplier);
		await page.goto(`/app/supplier/${encodeURIComponent(supplier)}#calls`);
	});

	test.afterEach(async ({ page }) => {
		if (!callName) return;
		await page.evaluate((name) => frappe.xcall("frappe.client.delete", { doctype: "Call Log", name }), callName);
	});

	test("lists the call and keeps the tab on refresh", async ({ page }) => {
		const row = page.locator(".freepbx-calls__row", { hasText: "0715550187" }).first();
		await expect(row).toContainText("Missed");
		await page.reload();
		await expect(page.getByRole("tab", { name: "Calls" })).toHaveClass(/active/);
		await expect(page).toHaveURL(/#calls$/);
	});

	test("Call back opens the softphone", async ({ page }) => {
		needsPbx(test);
		await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);
		await page.locator(".freepbx-calls__row", { hasText: "0715550187" }).first().getByRole("button", { name: "Call back" }).click();
		await page.getByRole("button", { name: "Call", exact: true }).click();
		const card = page.getByRole("region", { name: "Softphone" });
		await expect(card).toContainText("0715550187");
		await card.getByRole("button", { name: "Cancel" }).click();
	});
});
