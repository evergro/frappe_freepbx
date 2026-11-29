"""Read FreePBX's call records from its `asteriskcdrdb` database (spec 009 decision 1)."""

import pymysql
import pymysql.cursors

COLUMNS = (
	"calldate, src, dst, dcontext, channel, dstchannel, lastapp, duration, billsec, "
	"disposition, linkedid, recordingfile, cnum, sequence"
)
# Asterisk writes a row when its leg hangs up, and `calldate` is when the leg started, so
# the window is on the end of the leg. Every row of a call in the window is read, so a
# call is never grouped from half its rows. Calls longer than a day are not expected.
CALLS_ENDED_SINCE = f"""
	SELECT {COLUMNS} FROM cdr
	WHERE linkedid IN (
		SELECT linkedid FROM cdr
		WHERE calldate >= %(since)s - INTERVAL 1 DAY
		AND calldate + INTERVAL duration SECOND >= %(since)s
	)
	ORDER BY calldate, sequence
"""


def fetch_rows(settings, since) -> list[dict]:
	"""CDR rows of every call that ended at or after `since`, in the PBX's time zone."""
	connection = pymysql.connect(
		host=settings.cdr_host,
		port=int(settings.cdr_port or 3306),
		user=settings.cdr_user,
		password=settings.get_password("cdr_password"),
		database=settings.cdr_database or "asteriskcdrdb",
		connect_timeout=10,
		read_timeout=60,
		cursorclass=pymysql.cursors.DictCursor,
	)
	try:
		with connection.cursor() as cursor:
			cursor.execute(CALLS_ENDED_SINCE, {"since": since})
			return list(cursor.fetchall())
	finally:
		connection.close()
