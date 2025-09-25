// Copyright (c) 2025, match systems and contributors
// For license information, please see license.txt

frappe.query_reports["Enrolled Student Report"] = {
    "filters": [
        {
            "fieldname": "program_name",
            "label": __("Program Name"),
            "fieldtype": "Link",
            "options": "Program",
            "width": 100
        },
        {
            "fieldname": "program_type",
            "label": __("Program Type"),
            "fieldtype": "Link",
            "options": "Program",
            "get_query": function() {
                return {
                    "query": "frappe.desk.search.search_link",
                    "filters": {
                        "doctype": "Program",
                        "fields": ["program_type"],
                        "distinct": 1
                    }
                };
            },
            "width": 100
        },
        {
            "fieldname": "enrollment_date_from",
            "label": __("Enrollment Date From"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "enrollment_date_to",
            "label": __("Enrollment Date To"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "program_status",
            "label": __("Program Status"),
            "fieldtype": "Select",
            "options": ["", "Not Started", "Ongoing", "Completed"],
            "width": 100
        },
        {
            "fieldname": "batch_number",
            "label": __("Batch Number"),
            "fieldtype": "Data",
            "width": 100
        }
    ],
    "formatter": function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);

        // Style Program Status with font changes and colors
        if (column.fieldname == "program_status") {
            if (data.program_status == "Not Started") {
                value = `<span style="font-family: Arial; font-weight: bold; color: green;">${value}</span>`;
            } else if (data.program_status == "Ongoing") {
                value = `<span style="font-family: Times New Roman; font-style: italic; color: green;">${value}</span>`;
            } else if (data.program_status == "Completed") {
                value = `<span style="font-family: Courier New; text-decoration: underline; color: red;">${value}</span>`;
            }
        }

        // Style Paid Amount (green)
        if (column.fieldname == "paid_amount") {
            value = `<span style="color: green;">${value}</span>`;
        }

        // Style Pending Amount (red)
        if (column.fieldname == "pending_amount") {
            value = `<span style="color: red;">${value}</span>`;
        }

        return value;
    }
};