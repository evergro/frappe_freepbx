app_name = "freepbx"
app_title = "Freepbx"
app_publisher = "Evergro Digital"
app_description = "Freepbx Sip intergration to Frappe"
app_email = "hello@digital.evergro.co.za"
app_license = "AGPL-3.0-only"

# The CRM app provides the call popup, call logs and telephony agents we extend.
required_apps = ["frappe"]

# Adds the "FreePBX" calling medium to CRM and the agent fields it needs.
# Both run again on every `bench migrate`, so a CRM upgrade cannot undo them.
app_include_js = "softphone.bundle.js"

boot_session = "freepbx.boot.boot_session"

# A new login makes the user Available again on their next connection (spec 006 decision 1b).
on_login = "freepbx.services.availability.on_login"

doctype_js = {
	"Customer": ["public/js/desk/mobile_call_button.js", "public/js/desk/calls_tab.js"],
	"Supplier": ["public/js/desk/mobile_call_button.js", "public/js/desk/calls_tab.js"],
	"Lead": "public/js/desk/calls_tab.js",
	"Contact": "public/js/desk/calls_tab.js",
}

# Call Log and CRM Call Log are kept in step both ways (spec 007). on_update also runs on insert.
doc_events = {
	"Call Log": {
		"validate": "freepbx.services.call_history.protect_call_facts",
		"on_trash": [
			"freepbx.services.call_history.prevent_delete",
			"freepbx.services.mirror.delete_copy",
		],
		"on_update": "freepbx.services.mirror.copy_to_crm",
	},
	"CRM Call Log": {
		"validate": "freepbx.services.call_history.protect_call_facts",
		"on_trash": [
			"freepbx.services.call_history.prevent_delete",
			"freepbx.services.mirror.delete_copy",
		],
		"on_update": "freepbx.services.mirror.copy_to_erpnext",
	},
	"FCRM Note": {"on_update": "freepbx.services.mirror.copy_note_to_erpnext"},
}

scheduler_events = {
	"cron": {
		"*/5 * * * *": ["freepbx.services.cdr.sync.sync_calls"],
	},
}

after_install = "freepbx.install.after_install"
after_migrate = "freepbx.install.after_migrate"

# Tell the CRM frontend that FreePBX is an enabled call integration, without
# editing crm.integrations.api in the CRM fork.
# Serves CRM's own /crm page with our softphone added, without changing CRM (spec 008).
page_renderer = ["freepbx.crm_page.CRMPage"]

override_whitelisted_methods = {
	"crm.integrations.api.is_call_integration_enabled": "freepbx.overrides.is_call_integration_enabled",
	"crm.integrations.api.get_recording_url": "freepbx.overrides.get_recording_url",
}


fixtures = [
	{"dt": "Role", "filters": [["name", "in", ["FreePBX Agent", "FreePBX Manager"]]]},
]

permission_query_conditions = {
	"FreePBX Telephony Agent": "freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent.get_permission_query_conditions",
	"FreePBX Call Classification": "freepbx.freepbx.doctype.freepbx_call_classification.freepbx_call_classification.get_permission_query_conditions",
}

has_permission = {
	"FreePBX Telephony Agent": "freepbx.freepbx.doctype.freepbx_telephony_agent.freepbx_telephony_agent.has_permission",
	"FreePBX Call Classification": "freepbx.freepbx.doctype.freepbx_call_classification.freepbx_call_classification.has_permission",
}
