import frappe


def execute():
	"""The report was saved as a custom script report with an empty script, so it failed on
	opening. Marking it standard makes it run the code that ships in match_edu_v2."""
	name = "Daily Collection Report"
	report = frappe.db.get_value("Report", name, ["is_standard", "report_script", "module"], as_dict=True)

	if not report or report.module != "Match Edu V2" or report.is_standard == "Yes" or report.report_script:
		return

	frappe.db.set_value("Report", name, "is_standard", "Yes", update_modified=False)
	frappe.clear_document_cache("Report", name)
