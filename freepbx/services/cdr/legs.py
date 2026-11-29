"""Turn FreePBX CDR rows into one call per staff leg (spec 009 decisions 3, 4 and 6).

Plain Python, no Frappe, so every rule here is tested with fake rows."""

import re
from dataclasses import dataclass, field
from datetime import timedelta

DEVICE_CHANNEL = re.compile(r"^(?:PJSIP|SIP|IAX2)/(\d+)-")
VOICEMAIL = "VoiceMail"


def get_digits(number: str | None) -> str:
	return re.sub(r"\D", "", number or "")


def is_outside_number(number: str | None, match_digits: int) -> bool:
	"""Long enough to be a phone number, the same rule the app matches people with."""
	return len(get_digits(number)) >= match_digits


def is_extension(number: str | None, match_digits: int) -> bool:
	return bool(number) and number.isdigit() and len(number) < match_digits


def get_device(channel: str | None, match_digits: int) -> str | None:
	"""The staff device a channel belongs to (`PJSIP/305-0000004f` is 305), or None for a trunk."""
	match = DEVICE_CHANNEL.match(channel or "")
	if match and is_extension(match.group(1), match_digits):
		return match.group(1)
	return None


def get_row_end(row: dict):
	return row["calldate"] + timedelta(seconds=row["duration"] or 0)


def is_voicemail(row: dict) -> bool:
	return row["lastapp"] == VOICEMAIL


def is_answered(row: dict) -> bool:
	"""Answered by a person. Voicemail also answers, but for staff that is a missed call."""
	return row["disposition"] == "ANSWERED" and not is_voicemail(row)


@dataclass
class CallLeg:
	linkedid: str
	extension: str
	direction: str
	remote_number: str
	rows: list = field(default_factory=list)

	@property
	def call_id(self) -> str:
		return f"cdr-{self.linkedid}-{self.extension}"

	@property
	def start_time(self):
		return min(row["calldate"] for row in self.rows)

	@property
	def end_time(self):
		return max(get_row_end(row) for row in self.rows)

	@property
	def answered_row(self) -> dict | None:
		return next((row for row in self.rows if is_answered(row)), None)

	@property
	def duration(self) -> int:
		row = self.answered_row
		return int(row["billsec"] or 0) if row else 0

	@property
	def recording_file(self) -> str | None:
		return next((row["recordingfile"] for row in self.rows if row.get("recordingfile")), None)

	@property
	def status(self) -> str:
		if self.answered_row:
			return "Completed"
		dispositions = {row["disposition"] for row in self.rows}
		if "NO ANSWER" in dispositions or any(is_voicemail(row) for row in self.rows):
			return "No Answer"
		if "BUSY" in dispositions:
			return "Busy"
		return "Failed"


def get_staff_side(row: dict, match_digits: int) -> tuple[str, str, str] | None:
	"""(direction, extension, outside number) for a row, or None when it has no staff
	extension and outside party: feature codes, internal calls and follow-me checks."""
	destination = (row["dst"] or "").strip()
	if destination.startswith("*"):
		return None
	if is_outside_number(destination, match_digits):
		extension = row["cnum"] if is_extension(row["cnum"], match_digits) else None
		extension = extension or get_device(row["channel"], match_digits)
		return ("Outgoing", extension, destination) if extension else None
	if get_device(row["channel"], match_digits):
		return None
	# A ring group's number is in `dst`, the extension that rang is in `dstchannel`.
	# A voicemail row has no `dstchannel`, and its `dst` is the extension.
	extension = get_device(row["dstchannel"], match_digits)
	extension = extension or (destination if is_extension(destination, match_digits) else None)
	if not extension:
		return None
	caller = (row["src"] or "").strip()
	return "Incoming", extension, caller if get_digits(caller) else "Anonymous"


def group_legs(rows: list[dict], match_digits: int) -> list[CallLeg]:
	"""One CallLeg per call and staff extension, in the order the calls started."""
	legs: dict[tuple[str, str], CallLeg] = {}
	for row in sorted(rows, key=lambda row: (row["calldate"], row.get("sequence") or 0)):
		side = get_staff_side(row, match_digits)
		if not side:
			continue
		direction, extension, remote_number = side
		key = (row["linkedid"], extension)
		if key not in legs:
			legs[key] = CallLeg(row["linkedid"], extension, direction, remote_number)
		legs[key].rows.append(row)
	return list(legs.values())
