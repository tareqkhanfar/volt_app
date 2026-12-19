# -*- coding: utf-8 -*-
# Copyright (c) 2025, match systems and contributors
# For license information, please see license.txt
import frappe
from frappe import _

from volt_app.volt_app.report.program_statistics.program_statistics import get_enrollments_by_program

def execute(filters=None):
    """
    Frappe Script Report: Program Schedule Report
    """
    filters = filters or {}
    
    columns = [
        {"label": _("Program Name"), "fieldname": "program_link", "fieldtype": "Link", "options": "Program", "width": 150},
        {"label": _("Batch Number"), "fieldname": "batch_number", "fieldtype": "Data", "width": 100},
        {"label": _("Program Type"), "fieldname": "program_type", "fieldtype": "Link", "options": "Program Type", "width": 120},
        {"label": _("Days Selected"), "fieldname": "days_selected", "fieldtype": "Data", "width": 150},
        {"label": _("Time Period"), "fieldname": "time_period", "fieldtype": "Data", "width": 100},
        {"label": _("Total Students"), "fieldname": "total_students", "fieldtype": "Int", "width": 100},
    ]
    
    # Build dynamic conditions
    conditions = ""
    values = []
    
    if filters.get("program_name"):
        conditions += " AND p.name = %s"
        values.append(filters["program_name"])
    if filters.get("program_type"):
        conditions += " AND p.program_type = %s"
        values.append(filters["program_type"])
    if filters.get("from_date"):
        conditions += " AND p.start_date >= %s"
        values.append(filters["from_date"])
    if filters.get("to_date"):
        conditions += " AND p.end_date <= %s"
        values.append(filters["to_date"])
    if filters.get("time_period"):
        conditions += " AND p.time_period = %s"
        values.append(filters["time_period"])
    if filters.get("batch_number"):
        conditions += " AND p.batch_number LIKE %s"
        values.append(f"%{filters['batch_number']}%")

    data = frappe.db.sql(f"""
        SELECT
            p.name as program_link,
            COALESCE(p.batch_number, '') as batch_number,
            COALESCE(p.program_type, '') as program_type,
            COALESCE(CONCAT(
                IF(p.sunday=1,'Sun ',''),
                IF(p.monday=1,'Mon ',''),
                IF(p.tuesday=1,'Tue ',''),
                IF(p.wednesday=1,'Wed ',''),
                IF(p.thursday=1,'Thu ',''),
                IF(p.friday=1,'Fri ',''),
                IF(p.saturday=1,'Sat ','')
            ), '') as days_selected,
            COALESCE(p.time_period, '') as time_period
        FROM `tabProgram` p
        WHERE p.docstatus = 0 {conditions}
        ORDER BY p.start_date DESC
    """, tuple(values), as_dict=True)

    # Students counted: 1 = enabled, 0 = disabled, None = all
    enabled = {"Enabled": 1, "Disabled": 0}.get(filters.get("student_status"))
    enrollments = get_enrollments_by_program(enabled)

    if enabled is not None:
        # Programs without a student of the chosen status would only be rows of zeros.
        data = [row for row in data if row.program_link in enrollments]

    for row in data:
        row["total_students"] = enrollments.get(row.program_link, 0)

    return columns, data
