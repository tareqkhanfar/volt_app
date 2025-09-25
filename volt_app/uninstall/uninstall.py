import frappe

def drop_program_custom_columns():
    columns_to_drop = [
        "program_type", "batch_number", "start_date", "end_date", "duration_days",
        "program_status", "sunday", "monday", "tuesday", "wednesday",
        "thursday", "friday", "saturday", "from_time", "to_time",
        "time_period", "total_hours", "room_number", "location"
    ]

    for col in columns_to_drop:
        try:
            frappe.db.sql(f"ALTER TABLE `tabProgram` DROP COLUMN `{col}`")
            frappe.msgprint(f"Dropped column: {col}")
        except Exception as e:
            frappe.log_error(f"Failed to drop column {col}: {e}")
