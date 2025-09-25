import frappe

def execute():
    if not frappe.db.exists("Custom Field", {"dt": "Program", "fieldname": "program_title_name"}):
        frappe.get_doc({
            "doctype": "Custom Field",
            "dt": "Program",
            "fieldname": "program_title_name",
            "label": "Program Title Name",
            "fieldtype": "Data",
            "insert_before": "program_name",
            "in_list_view": 1,
            "reqd": 0
        }).insert(ignore_permissions=True)

        frappe.db.set_value("DocType", "Program", "search_fields", "program_name,program_title_name")
        frappe.db.set_value("DocType", "Program", "title_field", "program_title_name")
        frappe.db.commit()
