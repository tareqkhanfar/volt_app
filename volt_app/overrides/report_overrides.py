import frappe
from frappe import _
from frappe.core.doctype.report.report import Report
from frappe.utils import flt

SOCIAL_SECURITY = "الضمان الاجتماعي"


class CustomReport(Report):
    """Adds Volt's own columns to standard reports. Their apps are shared with other customers."""

    def execute_module(self, filters):
        result = super().execute_module(filters)
        if self.name == "Salary Register":
            add_gross_after_social_security(*result[:2])
        return result


def add_gross_after_social_security(columns, data):
    if not columns:
        return

    fieldname = frappe.scrub(SOCIAL_SECURITY)
    for row in data:
        row["gross_after_social_security"] = flt(row.get("gross_pay")) - flt(row.get(fieldname))

    position = [column["fieldname"] for column in columns].index("net_pay") + 1
    columns.insert(
        position,
        {
            "label": _("Gross Pay - Social Security"),
            "fieldname": "gross_after_social_security",
            "fieldtype": "Currency",
            "options": "currency",
            "width": 200,
        },
    )
