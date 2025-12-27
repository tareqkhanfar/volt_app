// Copyright (c) 2025, match systems and contributors
// For license information, please see license.txt

frappe.query_reports["Enhanced Student Fees Collection"] = {
    "filters": [
        {
            "fieldname": "academic_year",
            "label": __("Academic Year"),
            "fieldtype": "Link",
            "options": "Academic Year",
            "default": frappe.defaults.get_user_default("Academic Year"),
            "reqd": 0
        },
        {
            "fieldname": "academic_term",
            "label": __("Academic Term"),
            "fieldtype": "Link",
            "options": "Academic Term",
            "reqd": 0
        },
        {
            "fieldname": "student",
            "label": __("Student"),
            "fieldtype": "Link",
            "options": "Student",
            "reqd": 0
        },
        {
            "fieldname": "program",
            "label": __("Program"),
            "fieldtype": "Link",
            "options": "Program",
            "reqd": 0
        },
        {
            "fieldname": "student_group",
            "label": __("Student Group"),
            "fieldtype": "Link",
            "options": "Student Group",
            "reqd": 0
        },
        {
            "fieldname": "fee_structure",
            "label": __("Fee Structure"),
            "fieldtype": "Link",
            "options": "Fee Structure",
            "reqd": 0
        },
        {
            "fieldname": "outstanding_amount",
            "label": __("Outstanding Amount"),
            "fieldtype": "Select",
            "options": "\nHas Outstanding\nFully Paid",
            "reqd": 0
        },
        {
            "fieldname": "from_date",
            "label": __("From Date"),
            "fieldtype": "Date",
            "reqd": 0
        },
        {
            "fieldname": "to_date",
            "label": __("To Date"),
            "fieldtype": "Date",
            "reqd": 0
        },
        {
            "fieldname": "company",
            "label": __("Company"),
            "fieldtype": "Link",
            "options": "Company",
            "default": frappe.defaults.get_user_default("Company"),
            "reqd": 0
        }
    ],
    
    "formatter": function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        
        // Highlight outstanding amounts in red
        if (column.fieldname == "outstanding_amount" && data && data.outstanding_amount > 0) {
            value = "<span style='color:red; font-weight:bold'>" + value + "</span>";
        }
        
        // Highlight paid amounts in green
        if (column.fieldname == "paid_amount" && data && data.paid_amount > 0) {
            value = "<span style='color:green; font-weight:bold'>" + value + "</span>";
        }
        
        // Make mobile numbers clickable
        if ((column.fieldname == "student_mobile" || column.fieldname == "guardian_mobile") && value) {
            value = "<a href='tel:" + value + "'>" + value + "</a>";
        }
        
        return value;
    }
};