// The logged-in user (FREEPBX_E2E_USER) is called on FREEPBX_E2E_EXTENSION by a second phone
// that registers as FREEPBX_E2E_CALLER_EXTENSION. See README.md.
const { expect, test } = require("@playwright/test");
const { callFrom, hangUpFarEnd, openFarEnd } = require("./far_end");
const { logIn, needsLogin, needsPbx } = require("./helpers");

const extension = process.env.FREEPBX_E2E_EXTENSION;

async function getLastCallStatus(page) {
	return page.evaluate(async (medium) => {
		const [call] = await frappe.xcall("frappe.client.get_list", {
			doctype: "Call Log",
			filters: { medium, type: "Incoming" },
			fields: ["status"],
			order_by: "creation desc",
			limit_page_length: 1,
		});
		return call?.status;
	}, extension);
}

test.describe("answer an incoming call", () => {
	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		needsPbx(test);
		test.skip(!extension || !process.env.FREEPBX_E2E_CALLER_EXTENSION, "Set the extensions to call");
		await logIn(page);
		await page.goto("/app");
		await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);
	});

	test("Accept moves the card to the call", async ({ page, context }) => {
		const farEnd = await openFarEnd(context);
		await callFrom(farEnd, extension);
		const card = page.getByRole("region", { name: "Softphone" });
		await expect(card).toContainText("Incoming call");
		await expect(card.locator("strong")).toContainText("Sales:");
		await card.getByRole("button", { name: "Accept" }).click();
		await expect(card.getByRole("button", { name: "Hang up" })).toBeVisible();
		await hangUpFarEnd(farEnd);
		await expect.poll(() => getLastCallStatus(page)).toBe("Completed");
	});

	test("Reject writes Canceled", async ({ page, context }) => {
		const farEnd = await openFarEnd(context);
		await callFrom(farEnd, extension);
		const card = page.getByRole("region", { name: "Softphone" });
		await card.getByRole("button", { name: "Reject" }).click();
		await expect.poll(() => getLastCallStatus(page)).toBe("Canceled");
	});

	test("a call nobody answers writes No Answer", async ({ page, context }) => {
		const farEnd = await openFarEnd(context);
		await callFrom(farEnd, extension);
		await expect(page.getByRole("region", { name: "Softphone" })).toContainText("Incoming call");
		await expect.poll(() => getLastCallStatus(page), { timeout: 100000 }).toBe("No Answer");
	});
});
