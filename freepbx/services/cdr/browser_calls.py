"""Find the browser's own record of a call in the CDR, so the call is stored once (spec 009
decision 5). The browser never learns the PBX's `linkedid` (Phase 0), so the match is by
extension, direction, number and the time the call started."""

from datetime import timedelta

import frappe

from freepbx.services.cdr.legs import CallLeg
from freepbx.services.numbers import get_match_key

MATCH_WINDOW = timedelta(seconds=60)
# Only these come from the CDR. The browser's record keeps its id, people, notes and owner.
CDR_FIELDS = ("status", "duration", "end_time", "recording_url")


def find_browser_call(doctype: str, leg: CallLeg, match_digits: int, claimed: set) -> str | None:
	"""The browser call record closest in time to the leg that no other leg has claimed.
	`creation` is when the browser started the call: `start_time` moves to the moment it
	was answered, so ringing time would push it out of the window."""
	key = get_match_key(leg.remote_number, match_digits)
	if len(key) < match_digits:
		return None
	candidates = [
		call
		for call in get_candidates(doctype, leg)
		if call.name not in claimed and get_match_key(call.number, match_digits) == key
	]
	best = min(candidates, key=lambda call: abs(call.creation - leg.start_time), default=None)
	if not best:
		return None
	claimed.add(best.name)
	return best.name


def get_candidates(doctype: str, leg: CallLeg) -> list:
	table = frappe.qb.DocType(doctype)
	number = table.to if leg.direction == "Outgoing" else table["from"]
	return (
		frappe.qb.from_(table)
		.select(table.name, table.creation, number.as_("number"))
		.where(table.id.like("fpbx-%"))
		.where(table.medium == leg.extension)
		.where(table.type == leg.direction)
		.where(table.creation[leg.start_time - MATCH_WINDOW : leg.start_time + MATCH_WINDOW])
		.run(as_dict=True)
	)
