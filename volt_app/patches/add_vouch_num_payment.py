import frappe
from frappe import _

def execute():
    """
    Patch to add or update the payment_vouch_num custom field in Payment Entry DocType
    and set it as the title_field and in search_fields.
    """
    fieldname = "payment_vouch_num"
    doctype = "Payment Entry"

    try:
        # Check if the custom field exists
        if frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": fieldname}):
            frappe.log_error(f"Custom Field {fieldname} already exists in {doctype}. Updating properties.", "Patch add_payment_vouch_num")
            # Update existing field properties
            frappe.db.set_value(
                "Custom Field",
                {"dt": doctype, "fieldname": fieldname},
                {
                    "label": "Payment Voucher Number",
                    "fieldtype": "Data",
                    "insert_before": "naming_series",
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
                "label": "Payment Voucher Number",
                "fieldtype": "Data",
                "insert_before": "naming_series",
                "in_list_view": 1,
                "reqd": 0
            }).insert(ignore_permissions=True)
            frappe.log_error(f"Custom Field {fieldname} created in {doctype}.", "Patch add_payment_vouch_num")

        # Update Payment Entry DocType search_fields and title_field
        frappe.db.set_value("DocType", doctype, {
            "search_fields": "reference_no,payment_vouch_num",
            "title_field": "payment_vouch_num"
        })
        frappe.db.commit()
        frappe.log_error(f"Updated search_fields and title_field for {doctype}.", "Patch add_payment_vouch_num")

    except Exception as e:
        # Log the error and continue to avoid breaking the migration
        frappe.log_error(f"Error in patch add_payment_vouch_num: {str(e)}", "Patch add_payment_vouch_num")
        frappe.msgprint(
            _("Failed to apply patch for payment_vouch_num: {0}. Check error log for details.").format(str(e)),
            title="Patch Error"
        )