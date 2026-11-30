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

// No PBX: the SIP config points at a closed local port, so the phone never reaches FreePBX.
// Needs a user with an enabled FreePBX Telephony Agent.
test("the task due date uses Desk's date picker", async ({ page }) => {
	needsLogin(test);
	await logIn(page);
	await page.route("**/freepbx.api.softphone.get_sip_config*", (route) =>
		route.fulfill({
			json: { message: { configured: true, domain: "pbx.invalid", wss_url: "ws://127.0.0.1:9/ws", extension: "9399", password: "x", call_types: [] } },
		})
	);
	await page.goto("/app");
	await page.waitForFunction(() => window.freepbx?.softphone);
	await page.evaluate(() => Object.assign(freepbx.softphone.state, { phase: "wrap", number: "0215550177", direction: "Outgoing" }));

	const card = page.getByRole("region", { name: "Softphone" });
	await card.getByRole("button", { name: "Add task" }).click();
	await card.getByLabel("Due date").click();
	const calendar = page.locator(".datepicker.active");
	await expect(calendar).toBeVisible();
	// The picker opens on Desk's today (the system time zone, which can be a day ahead of the browser's), and every month has a 15th.
	const shown = await page.evaluate(() => frappe.datetime.str_to_user(moment(frappe.datetime.get_today()).date(15).format("YYYY-MM-DD")));
	await calendar.locator(".datepicker--cell-day:not(.-other-month-)", { hasText: /^15$/ }).click();
	await expect(card.getByLabel("Due date")).toHaveValue(shown);
});
