// End-to-end tests against a running site, evergro.local by default. See tests/e2e/README.md.
const { defineConfig } = require("@playwright/test");

const baseURL = process.env.FREEPBX_E2E_URL || "http://evergro.local:8000";

module.exports = defineConfig({
	testDir: "tests/e2e",
	timeout: 120000,
	// A cold page takes up to 10 seconds to register with the PBX.
	expect: { timeout: 20000 },
	// Every test registers the same extension, and the PBX keeps one registration per extension.
	workers: 1,
	use: {
		baseURL,
		launchOptions: {
			args: [
				"--no-sandbox",
				"--use-fake-ui-for-media-stream",
				"--use-fake-device-for-media-stream",
				// The microphone needs a secure context, and a dev site is plain http.
				`--unsafely-treat-insecure-origin-as-secure=${baseURL}`,
			],
		},
	},
});
