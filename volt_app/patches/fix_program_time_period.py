import frappe

from volt_app.schedule_utils import get_time_period


def execute():
	"""Afternoon programs typed as 01:00 or 05:00 were stored as Morning."""
	for program in frappe.get_all("Program", fields=["name", "from_time", "time_period"]):
		period = get_time_period(program.from_time)
		if period and period != program.time_period:
			frappe.db.set_value("Program", program.name, "time_period", period, update_modified=False)
