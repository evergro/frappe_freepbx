"""Find a call's record made outside the sync, so the call is stored once (spec 009 decision 5):
the browser's own record, or one the old CRM fork logged. Neither knows the PBX's `linkedid`
(Phase 0), so the match is by extension, direction, number and the time the call started."""

from datetime import timedelta

import frappe

from freepbx.services.cdr.legs import CallLeg
from freepbx.services.numbers import get_match_key

MATCH_WINDOW = timedelta(seconds=60)
# Only these come from the CDR. The browser's record keeps its id, people, notes and owner.
CDR_FIELDS = ("status", "duration", "end_time", "recording_url")


def find_browser_call(doctype: str, leg: CallLeg, match_digits: int, claimed: set) -> str | None:
	"""The record closest in time to the leg that no other leg has claimed. A browser call's
	`creation` is when it started, because `start_time` moves to the moment it was answered. A
	call copied from the CRM fork was created later, so its `start_time` is the one that fits."""
	key = get_match_key(leg.remote_number, match_digits)
	if len(key) < match_digits:
		return None
	candidates = [
		call
		for call in get_candidates(doctype, leg)
		if call.name not in claimed and get_match_key(call.number, match_digits) == key
	]
	best = min(candidates, key=lambda call: get_distance(call, leg), default=None)
	if not best:
		return None
	claimed.add(best.name)
	return best.name


def get_distance(call, leg: CallLeg) -> timedelta:
	times = [moment for moment in (call.creation, call.start_time) if moment]
	return min(abs(moment - leg.start_time) for moment in times)


def get_candidates(doctype: str, leg: CallLeg) -> list:
	table = frappe.qb.DocType(doctype)
	number = table.to if leg.direction == "Outgoing" else table["from"]
	window = (leg.start_time - MATCH_WINDOW, leg.start_time + MATCH_WINDOW)
	return (
		frappe.qb.from_(table)
		.select(table.name, table.creation, table.start_time, number.as_("number"))
		.where(table.id.not_like("cdr-%"))
		.where(table.medium == leg.extension)
		.where(table.type == leg.direction)
		.where(table.creation[window[0] : window[1]] | table.start_time[window[0] : window[1]])
		.run(as_dict=True)
	)
