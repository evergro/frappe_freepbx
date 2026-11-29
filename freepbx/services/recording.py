"""Call recordings stay on FreePBX and are streamed on every play (spec 009 decisions 8 to 8d)."""

import re
from urllib.parse import parse_qs, quote, urlencode, urlsplit

import frappe
import requests
from frappe import _
from werkzeug.wrappers import Response

RECORDING_METHOD = "/api/method/freepbx.api.recording.get_recording"
# FreePBX names a recording `<kind>-<numbers>-YYYYMMDD-HHMMSS-<uniqueid>.<format>` and keeps
# it in the folder of that day.
FILE_DATE = re.compile(r"-(\d{4})(\d{2})(\d{2})-\d{6}-")
SAFE_PATH = re.compile(r"^\d{4}/\d{2}/\d{2}/[A-Za-z0-9][A-Za-z0-9._+\-]*\.(?:wav|mp3|gsm)$")
PASSED_HEADERS = ("Content-Length", "Content-Range", "Accept-Ranges")
CHUNK_SIZE = 64 * 1024


def get_recording_path(recording_file: str | None) -> str | None:
	"""`YYYY/MM/DD/<name>` under the PBX's recordings folder, from the CDR's `recordingfile`."""
	name = (recording_file or "").rsplit("/", 1)[-1]
	date = FILE_DATE.search(name)
	if not date:
		return None
	path = "{}/{}/{}/{}".format(*date.groups(), name)
	return path if SAFE_PATH.match(path) else None


def get_recording_url(call_id: str, recording_file: str | None) -> str | None:
	path = get_recording_path(recording_file)
	if not path:
		return None
	return f"{RECORDING_METHOD}?{urlencode({'call_id': call_id, 'file': path})}"


def get_saved_path(recording_url: str | None) -> str:
	"""The file named in a call's saved `recording_url`. The browser never chooses the file."""
	if not (recording_url or "").startswith(RECORDING_METHOD + "?"):
		frappe.throw(_("This call has no recording."), frappe.DoesNotExistError)
	path = parse_qs(urlsplit(recording_url).query).get("file", [""])[0]
	if not SAFE_PATH.match(path):
		frappe.throw(_("This call's recording link is not valid."), frappe.ValidationError)
	return path


def stream_recording(path: str) -> Response:
	"""The file from the PBX, with the browser's Range passed through so the player can seek."""
	settings = frappe.get_single("FreePBX Settings")
	if not settings.recording_base_url:
		frappe.throw(_("Set the Recordings URL in FreePBX Settings."))
	headers = {"Range": frappe.get_request_header("Range")} if frappe.get_request_header("Range") else {}
	upstream = requests.get(
		settings.recording_base_url.rstrip("/") + "/" + quote(path),
		auth=(settings.recording_user, settings.get_password("recording_password", raise_exception=False)),
		headers=headers,
		stream=True,
		allow_redirects=False,
		timeout=(5, 30),
	)
	if upstream.status_code not in (200, 206):
		upstream.close()
		frappe.throw(
			_("FreePBX did not return the recording (HTTP {0}).").format(upstream.status_code),
			frappe.DoesNotExistError if upstream.status_code == 404 else frappe.ValidationError,
		)
	return build_response(upstream)


def build_response(upstream) -> Response:
	def chunks():
		try:
			yield from upstream.iter_content(chunk_size=CHUNK_SIZE)
		finally:
			upstream.close()

	response = Response(
		chunks(),
		status=upstream.status_code,
		mimetype=upstream.headers.get("Content-Type") or "audio/wav",
		direct_passthrough=True,
	)
	for header in PASSED_HEADERS:
		if upstream.headers.get(header):
			response.headers[header] = upstream.headers[header]
	response.headers["Cache-Control"] = "private, no-store"
	return response
