// FREEPBX_E2E_SUPPLIER names a Supplier. The test adds two Call Logs to it and deletes them after,
// so the user needs to create and delete Call Logs and change their own time zone (System Manager).
const { expect, test } = require("@playwright/test");
const { logIn, needsLogin, needsPbx } = require("./helpers");

const supplier = process.env.FREEPBX_E2E_SUPPLIER;
const START = "2026-01-15 10:00:00";
const CALLS = [
	{ type: "Incoming", status: "No Answer", from: "0715550187", to: "9398" },
	{ type: "Outgoing", status: "Completed", duration: 63, from: "9398", to: "0715550188", type_of_call: "No action" },
];

function insertCalls(page) {
	return page.evaluate(
		async ({ supplier, calls, start }) => {
			const names = [];
			for (const [index, call] of calls.entries()) {
				const doc = await frappe.xcall("frappe.client.insert", {
					doc: {
						doctype: "Call Log",
						id: `e2e-${Date.now()}-${index}`,
						start_time: start,
						links: [{ link_doctype: "Supplier", link_name: supplier }],
						...call,
					},
				});
				names.push(doc.name);
			}
			return names;
		},
		{ supplier, calls: CALLS, start: START }
	);
}

test.describe("Calls tab on a Supplier", () => {
	let callNames = [];

	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		test.skip(!supplier, "Set FREEPBX_E2E_SUPPLIER");
		await logIn(page);
		await page.goto("/app");
		callNames = await insertCalls(page);
		await page.goto(`/app/supplier/${encodeURIComponent(supplier)}#calls`);
	});

	test.afterEach(async ({ page }) => {
		await page.evaluate(
			(names) => Promise.all(names.map((name) => frappe.xcall("frappe.client.delete", { doctype: "Call Log", name }))),
			callNames
		);
	});

	test("lists the call and keeps the tab on refresh", async ({ page }) => {
		const row = page.locator(".freepbx-calls__row", { hasText: "0715550187" }).first();
		await expect(row).toContainText("Missed");
		await page.reload();
		await expect(page.getByRole("tab", { name: "Calls" })).toHaveClass(/active/);
		await expect(page).toHaveURL(/#calls$/);
	});

	test("lines up rows with and without an outcome", async ({ page }) => {
		const missed = page.locator(".freepbx-calls__row", { hasText: "0715550187" }).first();
		const answered = page.locator(".freepbx-calls__row", { hasText: "0715550188" }).first();
		await expect(answered).toContainText("No action");
		const left = (row) => row.locator(".freepbx-calls__who").evaluate((cell) => cell.getBoundingClientRect().left);
		expect(await left(missed)).toBe(await left(answered));
	});

	test("shows the time in the user's own time zone", async ({ page }) => {
		const zones = await page.evaluate(() => frappe.boot.time_zone);
		const userZone = zones.system === "Asia/Kolkata" ? "Africa/Johannesburg" : "Asia/Kolkata";
		await page.evaluate((zone) => frappe.xcall("frappe.client.set_value", { doctype: "User", name: frappe.session.user, fieldname: "time_zone", value: zone }), userZone);
		try {
			await page.reload();
			const expected = await page.evaluate(
				({ start, system, user }) => moment.tz(start, system).tz(user).format("HH:mm"),
				{ start: START, system: zones.system, user: userZone }
			);
			await expect(page.locator(".freepbx-calls__row", { hasText: "0715550187" }).first()).toContainText(expected);
		} finally {
			await page.evaluate((zone) => frappe.xcall("frappe.client.set_value", { doctype: "User", name: frappe.session.user, fieldname: "time_zone", value: zone }), zones.user);
		}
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
