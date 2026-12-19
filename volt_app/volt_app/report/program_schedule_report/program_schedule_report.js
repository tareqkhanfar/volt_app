// Copyright (c) 2025, match systems and contributors
// For license information, please see license.txt

frappe.query_reports["Program Schedule Report"] = {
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
            "options": "Program Type",
            "width": 100
        },
        {
            "fieldname": "from_date",
            "label": __("From Date"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "to_date",
            "label": __("To Date"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "time_period",
            "label": __("Time Period"),
            "fieldtype": "Select",
            "options": ["", "Morning", "Evening"],
            "width": 100
        },
        {
            "fieldname": "batch_number",
            "label": __("Batch Number"),
            "fieldtype": "Data",
            "width": 100
        },
        {
            // Empty = all students
            "fieldname": "student_status",
            "label": __("Student Status"),
            "fieldtype": "Select",
            "options": ["", "Enabled", "Disabled"],
            "width": 100
        }
    ],
    "formatter": function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);

        // The total row has no data of its own.
        if (!data) return value;

        // Style Time Period
        if (column.fieldname == "time_period") {
            if (data.time_period == "Morning") {
                value = `<span style="color: #27ae60; font-weight: bold;">${value}</span>`;
            } else if (data.time_period == "Evening") {
                value = `<span style="color: #e67e22; font-weight: bold;">${value}</span>`;
            } else {
                value = `<span style="color: #7f8c8d;">${value}</span>`;
            }
        }

        // Style Total Students (green if >0, red if 0)
        if (column.fieldname == "total_students") {
            let students = parseInt(data.total_students);
            if (students > 0) {
                value = `<span style="color: green;">${value}</span>`;
            } else {
                value = `<span style="color: red;">${value}</span>`;
            }
        }

        // Style Days Selected (bold)
        if (column.fieldname == "days_selected") {
            value = `<span style="font-weight: bold;">${value}</span>`;
        }

        return value;
    }
};