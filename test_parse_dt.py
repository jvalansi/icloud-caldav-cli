"""Bare dates must land on the user's local day, not the server's (UTC)."""
import os

os.environ.pop("CALDAV_TIMEZONE", None)
os.environ["USER_TZ"] = "America/Los_Angeles"

from calendar_tool import _parse_dt

dt = _parse_dt("2026-10-30")
assert dt.utcoffset().total_seconds() == -7 * 3600, dt
assert dt.date().isoformat() == "2026-10-30", dt
print("ok", dt.isoformat())
