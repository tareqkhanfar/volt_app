import frappe

# Reports whose figures can be added up. Frappe keeps the old add_total_row value when it
# re-imports an existing report, so changing the report's JSON is not enough.
# Left out on purpose: "Student Statement of Account" and "Guardian Fees Statement" already end
# with their own totals, and "Students Without Fees" has no figures.
REPORTS = (
	"Program Statistics",
	"Enrolled Student Report",
	"Program Schedule Report",
	"Employee Advance and claimed",
)


def execute():
	for report in REPORTS:
		if frappe.db.exists("Report", report):
			frappe.db.set_value("Report", report, "add_total_row", 1, update_modified=False)

	# The standard version of this report (a script) adds its own subtotals; only the
	# site-level query version needs the total row.
	summary = "Students By Guardian Fees Summary"
	if frappe.db.get_value("Report", summary, "report_type") == "Query Report":
		frappe.db.set_value("Report", summary, "add_total_row", 1, update_modified=False)

	frappe.clear_cache()
