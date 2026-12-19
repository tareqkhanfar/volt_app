// Copyright (c) 2025, match systems and contributors
// For license information, please see license.txt

frappe.query_reports["Program Statistics"] = {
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
            "fieldname": "start_date",
            "label": __("Start Date"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "end_date",
            "label": __("End Date"),
            "fieldtype": "Date",
            "width": 100
        },
        {
            "fieldname": "batch_number",
            "label": __("Batch Number"),
            "fieldtype": "Data",
            "width": 100
        },
        {
            "fieldname": "program_status",
            "label": __("Program Status"),
            "fieldtype": "Select",
            "options": ["", "Not Started", "Ongoing", "Completed", "Cancelled", "Postponed"],
            "width": 100
        },
        {
            "fieldname": "from",
            "label": __("From"),
            "fieldtype": "Time",
            "width": 100
        },
        {
            "fieldname": "to",
            "label": __("To"),
            "fieldtype": "Time",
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
            "fieldname": "days_selected",
            "label": __("Days Selected"),
            "fieldtype": "MultiSelect",
            "options": "Sun\nMon\nTue\nWed\nThu\nFri\nSat",
            "width": 100
        },
        {
            "fieldname": "location",
            "label": __("Location"),
            "fieldtype": "Link",
            "options": "Location",
            "width": 100
        },
        {
            "fieldname": "room_number",
            "label": __("Room Number"),
            "fieldtype": "Link",
            "options": "Room",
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
    "get_datatable_options": function(options) {
        const column_total = options.hooks && options.hooks.columnTotal;
        return Object.assign(options, {
            hooks: Object.assign({}, options.hooks, {
                // Called with the datatable as `this`, for the rows currently visible.
                columnTotal: function(values, cell) {
                    const fieldname = cell.column.fieldname;
                    if (["session_hours", "from", "to"].includes(fieldname)) return "";
                    if (fieldname === "collection_rate") {
                        // The rate of the totals, not the average of the rates.
                        const sum = (name) => {
                            const col = this.datamanager.getColumns().find(c => c.fieldname === name);
                            return this.bodyRenderer.visibleRows.reduce(
                                (total, r) => total + flt(r[col.colIndex].content), 0);
                        };
                        const grand_total = sum("grand_total");
                        return grand_total ? flt(sum("total_collected") / grand_total * 100, 2) : 0;
                    }
                    return column_total ? column_total.call(this, values, cell) : null;
                }
            })
        });
    },
    "formatter": function(value, row, column, data, default_formatter) {
        if (column.fieldname == "collection_rate" && value !== "" && value != null) {
            value = format_number(flt(value), null, 2) + "%";
        }
        value = default_formatter(value, row, column, data);

        // The total row has no data of its own.
        if (!data) return value;

        // Style Program Status
        if (column.fieldname == "program_status") {
            if (data.program_status == "Not Started") {
                value = `<span style="font-family: Arial; font-weight: bold;">${value}</span>`;
            } else if (data.program_status == "Ongoing") {
                value = `<span style="font-family: Times New Roman; font-style: italic;">${value}</span>`;
            } else if (data.program_status == "Completed" || data.program_status == "Cancelled" || data.program_status == "Postponed") {
                value = `<span style="font-family: Courier New; text-decoration: underline;">${value}</span>`;
            }
        }

        // Style Total Collected (green)
        if (column.fieldname == "total_collected") {
            value = `<span style="color: green;">${value}</span>`;
        }

        // Style Total Outstanding Amount (red)
        if (column.fieldname == "total_outstanding_amount") {
            value = `<span style="color: red;">${value}</span>`;
        }

        // Style Collection Rate (red if zero, green otherwise)
        if (column.fieldname == "collection_rate") {
            let rate = parseFloat(data.collection_rate);
            if (rate === 0) {
                value = `<span style="color: red;">${value}</span>`;
            } else {
                value = `<span style="color: green;">${value}</span>`;
            }
        }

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

        // Style Days Selected (bold)
        if (column.fieldname == "days_selected") {
            value = `<span style="font-weight: bold;">${value}</span>`;
        }

        // Style hours (blue if >0, red if 0)
        if (column.fieldname == "total_hours" || column.fieldname == "session_hours") {
            let hours = flt(data[column.fieldname]);
            if (hours > 0) {
                value = `<span style="color: #3498db;">${value}</span>`;
            } else {
                value = `<span style="color: red;">${value}</span>`;
            }
        }

        // Style Location and Room Number (bold if non-empty)
        if (column.fieldname == "location" || column.fieldname == "room_number") {
            if (value) {
                value = `<span style="font-weight: bold;">${value}</span>`;
            }
        }

        return value;
    }
};