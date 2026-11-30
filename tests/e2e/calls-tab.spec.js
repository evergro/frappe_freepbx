// The tests make a Supplier "(test)" and add two Call Logs to it, then delete all of it (as Administrator, through bench). The missed call
// is from FREEPBX_E2E_OUTSIDE_NUMBER, the only number "Call back" may dial. The user needs to change their own time zone (System Manager).
const { expect, test } = require("@playwright/test");
const { deleteCalls, deleteParty, getOutsideNumber, logIn, makeParty, needsLogin, needsOutsideNumber, needsPbx } = require("./helpers");

// A made up number that nobody dials. The Supplier must not own the outside number, or the Calls tab shows its name instead of the number.
const SUPPLIER_NUMBER = "0115550199";
const START = "2026-01-15 10:00:00";
const MADE_UP_NUMBER = "0715550188";
const CALLS = [
	{ type: "Incoming", status: "No Answer", from: getOutsideNumber(), to: "9398" },
	{ type: "Outgoing", status: "Completed", duration: 63, from: "9398", to: MADE_UP_NUMBER, type_of_call: "No action" },
];

function insertCalls(page, supplier) {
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

// Real calls to the same number (the tests below ring it) show on the Supplier too, so the row is picked by its status.
function getMissedRow(page) {
	return page.locator(".freepbx-calls__row").filter({ hasText: getOutsideNumber() }).filter({ hasText: "Missed" }).first();
}

test.describe("Calls tab on a Supplier", () => {
	let callNames = [];
	let supplier;
	const outsideNumber = getOutsideNumber();

	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		supplier = makeParty("Supplier", SUPPLIER_NUMBER);
		await logIn(page);
		await page.goto("/app");
		callNames = await insertCalls(page, supplier);
		await page.goto(`/app/supplier/${encodeURIComponent(supplier)}#calls`);
	});

	test.afterEach(() => {
		deleteCalls(callNames);
		deleteParty("Supplier", supplier);
	});

	test("lists the call and keeps the tab on refresh", async ({ page }) => {
		const row = getMissedRow(page);
		await expect(row).toContainText("Missed");
		await page.reload();
		await expect(page.getByRole("tab", { name: "Calls" })).toHaveClass(/active/);
		await expect(page).toHaveURL(/#calls$/);
	});

	test("lines up rows with and without an outcome", async ({ page }) => {
		const missed = getMissedRow(page);
		const answered = page.locator(".freepbx-calls__row", { hasText: MADE_UP_NUMBER }).first();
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
			await expect(getMissedRow(page)).toContainText(expected);
		} finally {
			await page.evaluate((zone) => frappe.xcall("frappe.client.set_value", { doctype: "User", name: frappe.session.user, fieldname: "time_zone", value: zone }), zones.user);
		}
	});

	test("Call back opens the softphone", async ({ page }) => {
		needsOutsideNumber(test);
		needsPbx(test);
		await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);
		await getMissedRow(page).getByRole("button", { name: "Call back" }).click();
		await page.getByRole("button", { name: "Call", exact: true }).click();
		const card = page.getByRole("region", { name: "Softphone" });
		await expect(card).toContainText(outsideNumber);
		await card.getByRole("button", { name: "Cancel" }).click();
	});
});
