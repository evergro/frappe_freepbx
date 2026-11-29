// Our softphone on CRM's own /crm page (spec 008). Run it against a site with upstream CRM, and
// again after every CRM upgrade. The incoming call uses the same far end as incoming-call.spec.js.
const { expect, test } = require("@playwright/test");
const { callFrom, openFarEnd } = require("./far_end");
const { logIn, needsLogin, needsPbx } = require("./helpers");

const extension = process.env.FREEPBX_E2E_EXTENSION;
const crmNumber = process.env.FREEPBX_E2E_CRM_NUMBER;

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

	test("CRM's Call button on a lead calls through our phone", async ({ page }) => {
		test.skip(!crmNumber, "Set FREEPBX_E2E_CRM_NUMBER to a number that is safe to call");
		const lead = await insertLead(page, crmNumber);
		try {
			await page.goto(`/crm/leads/${lead.name}`);
			await expect.poll(() => page.evaluate(() => window.freepbx?.softphone?.state.registered)).toBe(true);
			page.on("dialog", (dialog) => dialog.accept());
			// The first button after the lead's title (the breadcrumb has the name too).
			const callButton = page.getByText(lead.lead_name, { exact: true }).last().locator("xpath=following::button[1]");
			await callButton.hover();
			await expect(page.getByText("Make a Call", { exact: true }).first()).toBeVisible();
			await callButton.click();
			const card = page.getByRole("region", { name: "Softphone" });
			await expect(card.locator(".freepbx-phone__name")).toHaveText(lead.lead_name);
			await expect(card).toContainText(`CRM Lead: ${lead.name}`);
			await card.getByRole("button", { name: /Hang up|Cancel/ }).first().click();
			// The phone saves the final status after the hang up; clean up only once it has.
			await expect.poll(() => getLastCallStatus(page)).toMatch(/Canceled|Completed|Busy|No Answer|Failed/);
		} finally {
			await deleteLead(page, lead.name);
		}
	});
});

// From inside /crm, so the request carries CRM's CSRF token.
async function insertLead(page, number) {
	return page.evaluate(async (mobile_no) => {
		const response = await fetch("/api/resource/CRM Lead", {
			method: "POST",
			headers: { "Content-Type": "application/json", "X-Frappe-CSRF-Token": window.csrf_token },
			body: JSON.stringify({ first_name: "FreePBX", last_name: "E2E Lead", mobile_no }),
		});
		if (!response.ok) throw new Error(`Could not add the test lead: ${response.status}`);
		return (await response.json()).data;
	}, number);
}

// The call log points at the lead, so it goes first or Frappe refuses to delete the lead.
async function deleteLead(page, name) {
	await page.evaluate(async (lead) => {
		const headers = { "X-Frappe-CSRF-Token": window.csrf_token };
		const filters = JSON.stringify([["reference_docname", "=", lead]]);
		const { data } = await (await fetch(`/api/resource/CRM Call Log?filters=${encodeURIComponent(filters)}`)).json();
		for (const { name } of data) {
			const response = await fetch(`/api/resource/CRM Call Log/${name}`, { method: "DELETE", headers });
			if (!response.ok) throw new Error(`Could not delete the test call ${name}: ${response.status}`);
		}
		const response = await fetch(`/api/resource/CRM Lead/${lead}`, { method: "DELETE", headers });
		if (!response.ok) throw new Error(`Could not delete the test lead ${lead}: ${response.status}`);
	}, name);
}
