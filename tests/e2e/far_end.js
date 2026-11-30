// A second SIP.js phone in its own page, used as the other side of a call. SIP.js is served
// from node_modules through a route, so no extra build is needed.
const fs = require("fs");
const path = require("path");

const SIP_LIB = path.join(__dirname, "../../node_modules/sip.js/lib");

async function openFarEnd(context) {
	const page = await context.newPage();
	await page.route("**/__far_end/**", (route) => {
		const file = new URL(route.request().url()).pathname.replace(/^\/__far_end\/sip\//, "");
		if (file.endsWith("page.html")) return route.fulfill({ contentType: "text/html", body: "<!doctype html><title>far end</title>" });
		return route.fulfill({ contentType: "text/javascript", body: fs.readFileSync(path.join(SIP_LIB, file)) });
	});
	await page.goto("/__far_end/page.html");
	await page.addScriptTag({ type: "module", content: 'import * as SIP from "/__far_end/sip/index.js"; window.SIP = SIP;' });
	await page.waitForFunction(() => window.SIP);
	return page;
}

// Calls `target` from the far end. Resolves once the INVITE is sent.
async function callFrom(page, target) {
	const env = {
		wss: process.env.FREEPBX_E2E_WSS,
		domain: process.env.FREEPBX_E2E_DOMAIN,
		extension: process.env.FREEPBX_E2E_CALLER_EXTENSION,
		password: process.env.FREEPBX_E2E_CALLER_PASSWORD,
	};
	await page.evaluate(
		async ({ env, target }) => {
			const { UserAgent, Inviter } = window.SIP;
			const userAgent = new UserAgent({
				uri: UserAgent.makeURI(`sip:${env.extension}@${env.domain}`),
				authorizationUsername: env.extension,
				authorizationPassword: env.password,
				transportOptions: { server: env.wss },
				displayName: `Sales: ${env.extension}`,
			});
			await userAgent.start();
			window.farCall = new Inviter(userAgent, UserAgent.makeURI(`sip:${target}@${env.domain}`));
			window.farCall.invite();
		},
		{ env, target },
	);
}

// Registers the caller extension and answers the first call that reaches it. Resolves once it is registered.
async function answerAtFarEnd(page) {
	const env = {
		wss: process.env.FREEPBX_E2E_WSS,
		domain: process.env.FREEPBX_E2E_DOMAIN,
		extension: process.env.FREEPBX_E2E_CALLER_EXTENSION,
		password: process.env.FREEPBX_E2E_CALLER_PASSWORD,
	};
	await page.evaluate(async (env) => {
		const { Registerer, UserAgent } = window.SIP;
		const userAgent = new UserAgent({
			uri: UserAgent.makeURI(`sip:${env.extension}@${env.domain}`),
			authorizationUsername: env.extension,
			authorizationPassword: env.password,
			transportOptions: { server: env.wss },
			delegate: {
				onInvite: (invitation) => {
					window.farCall = invitation;
					invitation.accept();
				},
			},
		});
		await userAgent.start();
		await new Registerer(userAgent).register();
	}, env);
}

async function hangUpFarEnd(page) {
	await page.evaluate(() => window.farCall?.state === "Established" ? window.farCall.bye() : window.farCall?.cancel());
}

module.exports = { answerAtFarEnd, callFrom, hangUpFarEnd, openFarEnd };
