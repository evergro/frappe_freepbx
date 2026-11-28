// After an answered call the card asks for the outcome and notes, and saves both on the Call Log.
// Uses the same far end as incoming-call.spec.js. See README.md.
const { expect, test } = require("@playwright/test");
const { callFrom, hangUpFarEnd, openFarEnd } = require("./far_end");
const { logIn, needsLogin, needsPbx } = require("./helpers");

const extension = process.env.FREEPBX_E2E_EXTENSION;

async function getLastCall(page) {
	return page.evaluate(async (medium) => {
		const [call] = await frappe.xcall("frappe.client.get_list", {
			doctype: "Call Log",
			filters: { medium, type: "Incoming" },
			fields: ["summary", "type_of_call"],
			order_by: "creation desc",
			limit_page_length: 1,
		});
		return call;
	}, extension);
}

test("notes and outcome are saved after a call", async ({ page, context }) => {
	needsLogin(test);
	needsPbx(test);
	test.skip(!extension || !process.env.FREEPBX_E2E_CALLER_EXTENSION, "Set the extensions to call");
	await logIn(page);
	await page.goto("/app");
	await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);

	const farEnd = await openFarEnd(context);
	await callFrom(farEnd, extension);
	const card = page.getByRole("region", { name: "Softphone" });
	await card.getByRole("button", { name: "Accept" }).click();
	await card.getByRole("textbox", { name: "Notes" }).fill("Wants the lawn cut on Thursday");
	await expect.poll(async () => (await getLastCall(page))?.summary).toBe("Wants the lawn cut on Thursday");

	await hangUpFarEnd(farEnd);
	await expect(card).toContainText("Call ended ·");
	await card.getByRole("combobox", { name: "Call outcome" }).selectOption("Schedule confirmed");
	await card.getByRole("button", { name: "Save and close" }).click();
	await expect(card).toBeHidden();
	expect(await getLastCall(page)).toEqual({ summary: "Wants the lawn cut on Thursday", type_of_call: "Schedule confirmed" });
});
