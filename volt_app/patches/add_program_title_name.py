import frappe
from frappe import _

def execute():
    """
    Patch to add or update the program_title_name custom field in Program DocType
    and set it as the title_field and in search_fields.
    """
    fieldname = "program_title_name"
    doctype = "Program"

    try:
        # Check if the custom field exists
        if frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": fieldname}):
            frappe.log_error(f"Custom Field {fieldname} already exists in {doctype}. Updating properties.", "Patch add_program_title_name")
            # Update existing field properties
            frappe.db.set_value(
                "Custom Field",
                {"dt": doctype, "fieldname": fieldname},
                {
                    "label": "Program Title Name",
                    "fieldtype": "Data",
                    "insert_before": "program_name",
                    "in_list_view": 1,
                    "reqd": 0
                }
            )
        else:
            # Create new custom field
            frappe.get_doc({
                "doctype": "Custom Field",
                "dt": doctype,
                "fieldname": fieldname,
                "label": "Program Title Name",
                "fieldtype": "Data",
                "insert_before": "program_name",
                "in_list_view": 1,
                "reqd": 0
            }).insert(ignore_permissions=True)
            frappe.log_error(f"Custom Field {fieldname} created in {doctype}.", "Patch add_program_title_name")

        # Update Program DocType search_fields and title_field
        frappe.db.set_value("DocType", doctype, {
            "search_fields": "program_name,program_title_name",
            "title_field": "program_title_name"
        })
        frappe.db.commit()
        frappe.log_error(f"Updated search_fields and title_field for {doctype}.", "Patch add_program_title_name")

    except Exception as e:
        # Log the error and continue to avoid breaking the migration
        frappe.log_error(f"Error in patch add_program_title_name: {str(e)}", "Patch add_program_title_name")
        frappe.msgprint(
            _("Failed to apply patch for program_title_name: {0}. Check error log for details.").format(str(e)),
            title="Patch Error"
        )