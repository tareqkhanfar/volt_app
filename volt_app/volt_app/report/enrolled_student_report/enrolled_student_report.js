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
            "options": "Program Type",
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

        // Style Grand Total (blue)
        if (column.fieldname == "grand_total") {
            value = `<span style="color: #3498db;">${value}</span>`;
        }

        // Style Paid Amount (green)
        if (column.fieldname == "paid_amount") {
            value = `<span style="color: green;">${value}</span>`;
        }

        // Style Outstanding Amount (red)
        if (column.fieldname == "outstanding_amount") {
            value = `<span style="color: red;">${value}</span>`;
        }

        return value;
    },
    "onload": function(report) {
        // Clear any existing custom messages to prevent duplicates
        report.page.wrapper.find('.custom-report-message').remove();

        // Function to display the summary at the end
        function displaySummary(message) {
            if (!message) {
                // Fallback: Basic count
                const totalEnrollments = report.data && report.data.length ? report.data.length : 0;
                message = __("Total Program Enrollments: {0}").format(totalEnrollments);
            }
            // Replace newlines with <br> for HTML display
            const formattedMessage = message.replace(/\n/g, '<br>');
            const $message = $(`
                <div class="custom-report-message" style="
                    font-size: 20px;
                    font-weight: bold;
                    background-color: #f5f5f5;
                    padding: 15px;
                    margin: 15px 0;
                    border-radius: 5px;
                    text-align: center;
                    color: #333;
                    border: 1px solid #ddd;
                ">
                    ${formattedMessage}
                </div>
            `);
            // Append after the result table
            report.page.wrapper.find('.result').after($message);
        }

        // Render after data load
        report.data_view && report.data_view.on('render', function() {
            displaySummary(report.message);
        });

        // Fallback if data already loaded
        if (report.data && report.data.length) {
            displaySummary(report.message);
        }
    }
};