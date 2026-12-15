# Copyright (c) 2026, match systems and contributors
# For license information, please see license.txt

"""Program times are typed on a 12-hour clock: 01:00 means 1 PM and a class
"10:00 to 01:00" is three hours long. Everything that reads them goes through here."""

from frappe.utils import flt, to_timedelta


def _seconds(value):
	if value is None or value == "":
		return None
	if isinstance(value, str):
		value = to_timedelta(value)
	return value.total_seconds()


def get_time_period(from_time):
	"""Morning / Evening. Hours 1 to 6 can only be afternoon classes here."""
	seconds = _seconds(from_time)
	if seconds is None:
		return None
	hour = int(seconds // 3600)
	return "Evening" if hour >= 12 or 1 <= hour <= 6 else "Morning"


def get_session_hours(from_time, to_time):
	"""Length of one class in hours; never negative."""
	start, end = _seconds(from_time), _seconds(to_time)
	if start is None or end is None:
		return 0
	hours = (end - start) / 3600
	while hours < 0:
		hours += 12
	return flt(hours, 2)


def format_time(value):
	seconds = _seconds(value)
	if seconds is None:
		return ""
	return f"{int(seconds // 3600):02d}:{int(seconds % 3600 // 60):02d}"
