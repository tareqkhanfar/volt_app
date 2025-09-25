# -*- coding: utf-8 -*-
# Copyright (c) 2025, match systems and contributors
# For license information, please see license.txt
import frappe
from frappe import _
from frappe.utils import flt, get_time, time_diff_in_hours

def execute(filters=None):
    """
    Frappe Script Report: Program Statistics
    """
    filters = filters or {}
    
    columns = [
        {"label": _("Program Name"), "fieldname": "program_name", "fieldtype": "Link", "options": "Program", "width": 200},
        {"label": _("Batch Number"), "fieldname": "batch_number", "fieldtype": "Data", "width": 100},
        {"label": _("Program Type"), "fieldname": "program_type", "fieldtype": "Link", "options": "Program Type", "width": 150},
        {"label": _("Days Selected"), "fieldname": "days_selected", "fieldtype": "Data", "width": 150},
        {"label": _("From"), "fieldname": "from", "fieldtype": "Time", "width": 100},
        {"label": _("To"), "fieldname": "to", "fieldtype": "Time", "width": 100},
        {"label": _("Time Period"), "fieldname": "time_period", "fieldtype": "Data", "width": 100},
        {"label": _("Total Hours"), "fieldname": "total_hours", "fieldtype": "Float", "width": 100},
        {"label": _("Location"), "fieldname": "location", "fieldtype": "Link", "options": "Location", "width": 120},
        {"label": _("Room Number"), "fieldname": "room_number", "fieldtype": "Link", "options": "Room", "width": 120},
        {"label": _("Start Date"), "fieldname": "start_date", "fieldtype": "Date", "width": 100},
        {"label": _("End Date"), "fieldname": "end_date", "fieldtype": "Date", "width": 100},
        {"label": _("Total Students"), "fieldname": "total_students", "fieldtype": "Int", "width": 100},
        {"label": _("Expected Revenue"), "fieldname": "expected_revenue", "fieldtype": "Currency", "width": 120},
        {"label": _("Total Collected"), "fieldname": "total_collected", "fieldtype": "Currency", "width": 120},
        {"label": _("Total Pending"), "fieldname": "total_pending", "fieldtype": "Currency", "width": 120},
        {"label": _("Collection Rate (%)"), "fieldname": "collection_rate", "fieldtype": "Percent", "width": 120},
        {"label": _("Program Status"), "fieldname": "program_status", "fieldtype": "Data", "width": 120},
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
    if filters.get("start_date"):
        conditions += " AND p.start_date >= %s"
        values.append(filters["start_date"])
    if filters.get("end_date"):
        conditions += " AND p.end_date <= %s"
        values.append(filters["end_date"])
    if filters.get("program_status"):
        conditions += " AND p.program_status = %s"
        values.append(filters["program_status"])
    if filters.get("batch_number"):
        conditions += " AND p.batch_number LIKE %s"
        values.append(f"%{filters['batch_number']}%")
    if filters.get("from"):
        conditions += " AND p.from_time >= %s"
        values.append(filters["from"])
    if filters.get("to"):
        conditions += " AND p.to_time <= %s"
        values.append(filters["to"])
    if filters.get("time_period"):
        conditions += " AND p.time_period = %s"
        values.append(filters["time_period"])
    if filters.get("location"):
        conditions += " AND p.location = %s"
        values.append(filters["location"])
    if filters.get("room_number"):
        conditions += " AND p.room_number = %s"
        values.append(filters["room_number"])
    if filters.get("days_selected"):
        days = filters["days_selected"].split()
        day_conditions = []
        day_map = {
            'Sun': 'sunday', 'Mon': 'monday', 'Tue': 'tuesday', 'Wed': 'wednesday',
            'Thu': 'thursday', 'Fri': 'friday', 'Sat': 'saturday'
        }
        for day in days:
            if day in day_map:
                day_conditions.append(f"p.{day_map[day]} = 1")
        if day_conditions:
            conditions += " AND (" + " OR ".join(day_conditions) + ")"

    data = frappe.db.sql(f"""
        SELECT
            p.name as program_name,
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
            COALESCE(p.from_time, '') as 'from',
            COALESCE(p.to_time, '') as 'to',
            COALESCE(p.time_period, '') as time_period,
            COALESCE(p.location, '') as location,
            COALESCE(p.room_number, '') as room_number,
            p.start_date,
            p.end_date,
            (SELECT COUNT(*) FROM `tabProgram Enrollment` pe WHERE pe.program = p.name AND pe.docstatus=1) as total_students,
            p.program_status
        FROM `tabProgram` p
        WHERE p.docstatus = 0 {conditions}
        ORDER BY p.start_date DESC
    """, tuple(values), as_dict=True)

    precision = 4

    for row in data:
        # Calculate total_hours
        total_hours = 0
        if row['from'] and row['to']:
            try:
                from_time = get_time(row['from'])
                to_time = get_time(row['to'])
                if from_time and to_time:  # Ensure both are not None
                    total_hours = flt(time_diff_in_hours(to_time, from_time), precision)
            except (ValueError, TypeError):
                total_hours = 0
        row['total_hours'] = total_hours

        # Financial calculations
        financial = frappe.db.sql("""
            SELECT
                SUM(fs.total_amount) AS expected_revenue,
                SUM(f.grand_total - f.outstanding_amount) AS total_collected,
                SUM(fs.total_amount - (f.grand_total - f.outstanding_amount)) AS total_pending
            FROM `tabProgram Enrollment` pe
            LEFT JOIN `tabFees` f ON f.student = pe.student AND f.program = pe.program
            LEFT JOIN `tabFee Structure` fs ON fs.name = f.fee_structure
            WHERE pe.program=%s AND pe.docstatus=1
        """, row.program_name, as_dict=1)[0]

        row['expected_revenue'] = flt(financial.expected_revenue or 0, precision)
        row['total_collected'] = flt(financial.total_collected or 0, precision)
        row['total_pending'] = flt(financial.total_pending or 0, precision)
        row['collection_rate'] = flt((row['total_collected'] / row['expected_revenue'] * 100) if row['expected_revenue'] else 0, precision)

    return columns, data