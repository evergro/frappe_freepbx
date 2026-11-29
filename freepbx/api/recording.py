import frappe

from freepbx.services.call_log import get_call_for_user
from freepbx.services.recording import get_saved_path, stream_recording


@frappe.whitelist(methods=["GET"])
def get_recording(call_id: str):
	"""Stream a call's recording from FreePBX. Only the users on the call and a FreePBX Manager
	may play it. The file comes from the saved call, never from the request (spec 009)."""
	call = get_call_for_user(call_id, frappe.session.user)
	return stream_recording(get_saved_path(call.recording_url))
