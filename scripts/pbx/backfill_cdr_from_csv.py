"""Load FreePBX's CSV call log into the CDR table for calls from before the table worked.

Runs on the PBX as root (spec 009, decision 10). Until 2026-11-29 Asterisk could not write
CDR to MySQL, so older calls are only in Master.csv. The CSV has no `linkedid` or
`recordingfile`, but its `uniqueid` is shared by every leg of a call and ends each
recording's file name, so both can be filled in.

Dry run:  sudo python3 - < scripts/pbx/backfill_cdr_from_csv.py
Apply:    sudo python3 - --apply < scripts/pbx/backfill_cdr_from_csv.py

Safe to run twice: rows are tagged `userfield = 'csv-backfill'`, and --apply replaces only
those. Remove them with: DELETE FROM asteriskcdrdb.cdr WHERE userfield = 'csv-backfill';
"""

import csv
import os
import subprocess
import sys

CSV_PATH = "/var/log/asterisk/cdr-csv/Master.csv"
RECORDINGS = "/var/spool/asterisk/monitor"
TAG = "csv-backfill"
AMA_FLAGS = {"OMIT": 1, "BILLING": 2, "DOCUMENTATION": 3}
EMPTY_WAV = 44  # a WAV header with no audio


def run_sql(sql: str) -> str:
	return subprocess.run(
		["mysql", "-N", "asteriskcdrdb"], input=sql, text=True, capture_output=True, check=True
	).stdout


def quote(value) -> str:
	if value is None or value == "":
		return "''"
	if isinstance(value, int):
		return str(value)
	return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def get_first_mysql_call() -> str:
	"""Calls from here on were written by Asterisk itself, so the CSV stops before them."""
	first = run_sql(f"SELECT MIN(calldate) FROM cdr WHERE userfield <> '{TAG}';").strip()
	return "9999-12-31 23:59:59" if first in ("", "NULL") else first


def get_recordings() -> dict:
	"""uniqueid -> file name, for recordings with audio in them."""
	files = {}
	for folder, _, names in os.walk(RECORDINGS):
		for name in names:
			if os.path.getsize(os.path.join(folder, name)) > EMPTY_WAV:
				files[os.path.splitext(name)[0].rsplit("-", 1)[-1]] = name
	return files


def to_row(fields: list, recordings: dict) -> dict:
	(_, src, dst, dcontext, clid, channel, dstchannel, lastapp, lastdata, start, _answer, _end,
	 duration, billsec, disposition, amaflags, uniqueid, _userfield) = fields  # fmt: skip
	return {
		"calldate": start,
		"clid": clid,
		"src": src,
		"dst": dst,
		"dcontext": dcontext,
		"channel": channel,
		"dstchannel": dstchannel,
		"lastapp": lastapp,
		"lastdata": lastdata[:80],
		"duration": int(duration or 0),
		"billsec": int(billsec or 0),
		"disposition": disposition,
		"amaflags": AMA_FLAGS.get(amaflags, 3),
		"uniqueid": uniqueid,
		"linkedid": uniqueid,
		"recordingfile": recordings.get(uniqueid, ""),
		"userfield": TAG,
		"sequence": 0,
	}


def get_rows() -> list[dict]:
	cutoff, recordings = get_first_mysql_call(), get_recordings()
	with open(CSV_PATH, newline="") as file:
		return [to_row(fields, recordings) for fields in csv.reader(file) if fields[9] < cutoff]


def build_sql(rows: list[dict]) -> str:
	statements = ["START TRANSACTION;", f"DELETE FROM cdr WHERE userfield = '{TAG}';"]
	for row in rows:
		columns = ", ".join(row)
		values = ", ".join(quote(value) for value in row.values())
		statements.append(f"INSERT INTO cdr ({columns}) VALUES ({values});")
	statements.append("COMMIT;")
	return "\n".join(statements)


def main():
	rows = get_rows()
	calls = {row["linkedid"] for row in rows}
	recorded = {row["linkedid"] for row in rows if row["recordingfile"]}
	print(f"{len(rows)} rows, {len(calls)} calls, {len(recorded)} with a recording")
	if "--apply" not in sys.argv:
		print("Dry run. Add --apply to write them.")
		return
	run_sql(build_sql(rows))
	print(run_sql(f"SELECT COUNT(*) FROM cdr WHERE userfield = '{TAG}';").strip(), "rows in cdr")


if __name__ == "__main__":
	main()
