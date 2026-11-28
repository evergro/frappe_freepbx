// End-to-end tests against a running site, evergro.local by default. See tests/e2e/README.md.
const { defineConfig } = require("@playwright/test");

module.exports = defineConfig({
	testDir: "tests/e2e",
	timeout: 60000,
	use: {
		baseURL: process.env.FREEPBX_E2E_URL || "http://evergro.local:8000",
		launchOptions: {
			args: ["--no-sandbox", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"],
		},
	},
});
