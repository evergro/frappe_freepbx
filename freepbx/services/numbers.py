import re

import frappe

DEFAULT_MATCH_DIGITS = 9


def get_match_digits() -> int:
	return frappe.db.get_single_value("FreePBX Settings", "match_digits") or DEFAULT_MATCH_DIGITS


def get_match_key(number: str, digits: int | None = None) -> str:
	"""The last digits of a number, so +27 82 555 0142 and 082 555 0142 are the same person."""
	return re.sub(r"\D", "", str(number or ""))[-(digits or get_match_digits()) :]
