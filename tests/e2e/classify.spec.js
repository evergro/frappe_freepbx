// Classify an unknown number as a Lead from the after-call screen (spec 010). No real call:
// the test ends a call to a made-up number through the same API the phone uses, then puts the
// phone on its after-call screen, so it needs no PBX. The logged-in user needs Sales User.
const { expect, test } = require("@playwright/test");
const { deleteClassification, logIn, needsLogin } = require("./helpers");

test.describe("Classify this number", () => {
	let key;

	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		await logIn(page);
		await page.goto("/app/todo");
		await expect.poll(() => page.evaluate(() => Boolean(window.freepbx?.softphone))).toBe(true);
		const number = `07155${String(Date.now()).slice(-5)}`;
		key = await page.evaluate(async (number) => {
			const call = await frappe.xcall("freepbx.api.call_log.start_call", { number, direction: "Incoming" });
			const ended = await frappe.xcall("freepbx.api.call_log.update_call", { call_id: call.name, status: "Completed" });
			const phone = window.freepbx.softphone;
			phone.callName = Promise.resolve(call.name);
			Object.assign(phone.state, {
				phase: "wrap",
				status: "Completed",
				number,
				direction: "Incoming",
				connectedAt: Date.now() - 60000,
				endedAt: Date.now(),
				classification: ended.classification,
				classifyAs: ended.classify_as,
			});
			return ended.classification;
		}, number);
	});

	test.afterEach(() => deleteClassification(key));

	test("makes a Lead and stops asking", async ({ page }) => {
		const card = page.getByRole("region", { name: "Softphone" });
		const question = card.getByRole("group", { name: "Classify this number" });
		await question.getByRole("button", { name: "Lead", exact: true }).click();
		await question.getByRole("textbox", { name: "Lead name" }).fill("Playwright Caller (test)");
		await question.getByRole("button", { name: "Make Lead" }).click();
		await expect(page.getByText("Lead Playwright Caller (test) now has this number and its calls")).toBeVisible();
		await expect(question).toBeHidden();
		const status = await page.evaluate((key) => frappe.xcall("frappe.client.get_value", { doctype: "FreePBX Call Classification", filters: { name: key }, fieldname: "status" }), key);
		expect(status.status).toBe("Classified");
	});
});
