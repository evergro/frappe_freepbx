// Our softphone on CRM's own /crm page (spec 008). Run it against a site with upstream CRM, and
// again after every CRM upgrade. The incoming call uses the same far end as incoming-call.spec.js.
const { expect, test } = require("@playwright/test");
const { callFrom, openFarEnd } = require("./far_end");
const { logIn, needsLogin, needsPbx } = require("./helpers");

const extension = process.env.FREEPBX_E2E_EXTENSION;

// Our own API, so the check works with ERPNext's Call Log and with CRM Call Log alone.
async function getLastCallStatus(page) {
	return page.evaluate(async () => {
		const response = await fetch("/api/method/freepbx.api.call_log.get_my_recent_calls?limit=1");
		const { message } = await response.json();
		return message[0]?.status;
	});
}

test.describe("softphone on /crm", () => {
	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		needsPbx(test);
		await logIn(page);
		await page.goto("/crm/leads/view/list");
		await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);
	});

	test("CRM's page loads once with our phone added", async ({ page }) => {
		const scripts = await page.evaluate(() => [...document.scripts].map((script) => script.src));
		expect(scripts.filter((src) => src.includes("/assets/crm/frontend/assets/index-"))).toHaveLength(1);
		expect(scripts.filter((src) => src.includes("crm_softphone.bundle."))).toHaveLength(1);
		await expect(page.locator("#app")).not.toBeEmpty();
	});

	test("an incoming call rings in /crm and Reject writes Canceled", async ({ page, context }) => {
		test.skip(!extension || !process.env.FREEPBX_E2E_CALLER_EXTENSION, "Set the extensions to call");
		const farEnd = await openFarEnd(context);
		await callFrom(farEnd, extension);
		const card = page.getByRole("region", { name: "Softphone" });
		await expect(card).toContainText("Incoming call");
		await card.getByRole("button", { name: "Reject" }).click();
		await expect.poll(() => getLastCallStatus(page)).toBe("Canceled");
	});
});
