// FREEPBX_E2E_RECORDING_FILE names a recording on the PBX, for example
// out-0715550187-305-20261129-074234-1795938154.185.wav. The test adds a Call Log for the
// logged-in user that points at it, plays it on the Supplier's Calls tab, and deletes it after.
const { expect, test } = require("@playwright/test");
const { logIn, needsLogin } = require("./helpers");

const supplier = process.env.FREEPBX_E2E_SUPPLIER;
const recordingFile = process.env.FREEPBX_E2E_RECORDING_FILE;

function getRecordingUrl(callId, file) {
	const [, year, month, day] = file.match(/-(\d{4})(\d{2})(\d{2})-\d{6}-/);
	const params = new URLSearchParams({ call_id: callId, file: `${year}/${month}/${day}/${file}` });
	return `/api/method/freepbx.api.recording.get_recording?${params}`;
}

test.describe("Recording on the Calls tab", () => {
	let callName;

	test.beforeEach(async ({ page }) => {
		needsLogin(test);
		test.skip(!supplier || !recordingFile, "Set FREEPBX_E2E_SUPPLIER and FREEPBX_E2E_RECORDING_FILE");
		await logIn(page);
		await page.goto("/app");
		const id = `fpbx-e2e${Date.now()}`;
		callName = await page.evaluate(
			async ({ id, supplier, recordingUrl }) => {
				const doc = await frappe.xcall("frappe.client.insert", {
					doc: {
						doctype: "Call Log",
						id,
						type: "Outgoing",
						status: "Completed",
						duration: 17,
						from: "9398",
						to: "0715550187",
						employee_user_id: frappe.session.user,
						start_time: frappe.datetime.now_datetime(),
						recording_url: recordingUrl,
						links: [{ link_doctype: "Supplier", link_name: supplier }],
					},
				});
				return doc.name;
			},
			{ id, supplier, recordingUrl: getRecordingUrl(id, recordingFile) }
		);
		await page.goto(`/app/supplier/${encodeURIComponent(supplier)}#calls`);
	});

	test.afterEach(async ({ page }) => {
		if (!callName) return;
		// The mirror (spec 007) copied the call to CRM Call Log when CRM is installed; deletes are not mirrored
		await page.evaluate(async (name) => {
			await frappe.xcall("frappe.client.delete", { doctype: "Call Log", name });
			if (frappe.boot.versions.crm) await frappe.xcall("frappe.client.delete", { doctype: "CRM Call Log", name }).catch(() => {});
		}, callName);
	});

	test("Listen plays the recording and seeks to the middle", async ({ page }) => {
		const row = page.locator(".freepbx-calls__row").filter({ has: page.getByRole("button", { name: "Listen" }) }).first();
		await row.getByRole("button", { name: "Listen" }).click();
		const player = row.locator("audio.freepbx-calls__player");
		await expect.poll(() => player.evaluate((audio) => audio.duration || 0)).toBeGreaterThan(1);
		const seeked = await player.evaluate(async (audio) => {
			audio.pause();
			audio.currentTime = audio.duration / 2;
			await new Promise((resolve) => audio.addEventListener("seeked", resolve, { once: true }));
			return { at: audio.currentTime, half: audio.duration / 2, error: audio.error };
		});
		expect(seeked.error).toBeNull();
		expect(Math.abs(seeked.at - seeked.half)).toBeLessThan(0.5);
	});
});
