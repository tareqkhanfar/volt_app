# -*- coding: utf-8 -*-
# Copyright (c) 2025, match systems and contributors
# For license information, please see license.txt
import frappe
from frappe import _
from frappe.utils import flt

from volt_app.schedule_utils import format_time, get_session_hours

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
        {"label": _("From"), "fieldname": "from", "fieldtype": "Data", "width": 100},
        {"label": _("To"), "fieldname": "to", "fieldtype": "Data", "width": 100},
        {"label": _("Time Period"), "fieldname": "time_period", "fieldtype": "Data", "width": 100},
        # Data, not Float/Percent: adding up session lengths or averaging rates would be wrong.
        {"label": _("Session Hours"), "fieldname": "session_hours", "fieldtype": "Data", "align": "right", "width": 110},
        {"label": _("Total Hours"), "fieldname": "total_hours", "fieldtype": "Int", "width": 100},
        {"label": _("Location"), "fieldname": "location", "fieldtype": "Link", "options": "Location", "width": 120},
        {"label": _("Room Number"), "fieldname": "room_number", "fieldtype": "Link", "options": "Room", "width": 120},
        {"label": _("Start Date"), "fieldname": "start_date", "fieldtype": "Date", "width": 100},
        {"label": _("End Date"), "fieldname": "end_date", "fieldtype": "Date", "width": 100},
        {"label": _("Total Students"), "fieldname": "total_students", "fieldtype": "Int", "width": 100},
        {"label": _("Total Fee Structure Amount"), "fieldname": "total_fee_structure", "fieldtype": "Currency", "width": 190},
        {"label": _("Grand Total"), "fieldname": "grand_total", "fieldtype": "Currency", "width": 120},
        {"label": _("Difference (Fee Structure - Grand Total)"), "fieldname": "fee_difference", "fieldtype": "Currency", "width": 270},
        {"label": _("Total Collected"), "fieldname": "total_collected", "fieldtype": "Currency", "width": 120},
        {"label": _("Total Outstanding Amount"), "fieldname": "total_outstanding_amount", "fieldtype": "Currency", "width": 120},
        {"label": _("Collection Rate (%)"), "fieldname": "collection_rate", "fieldtype": "Data", "align": "right", "width": 140},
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
        days = [d.strip() for d in filters["days_selected"].split(",") if d.strip()]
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

    # Students counted in the figures: 1 = enabled, 0 = disabled, None = all
    enabled = {"Enabled": 1, "Disabled": 0}.get(filters.get("student_status"))
    enrollments = get_enrollments_by_program(enabled)
    fees = get_fees_by_program(enabled)
    fee_structures = get_fee_structure_amounts()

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
            p.from_time as 'from',
            p.to_time as 'to',
            COALESCE(p.time_period, '') as time_period,
            COALESCE(p.location, '') as location,
            COALESCE(p.room_number, '') as room_number,
            p.total_hours,
            p.start_date,
            p.end_date,
            p.program_status
        FROM `tabProgram` p
        WHERE p.docstatus = 0 {conditions}
        ORDER BY p.start_date DESC
    """, tuple(values), as_dict=True)

    if enabled is not None:
        # Programs without a student of the chosen status would only be rows of zeros.
        data = [row for row in data if row.program_name in enrollments or row.program_name in fees]

    for row in data:
        row['total_students'] = enrollments.get(row.program_name, 0)
        row['session_hours'] = get_session_hours(row['from'], row['to'])
        row['from'] = format_time(row['from'])
        row['to'] = format_time(row['to'])

        totals = fees.get(row.program_name) or {}
        row['grand_total'] = flt(totals.get('grand_total'))
        row['total_outstanding_amount'] = flt(totals.get('outstanding'))
        # What the students would owe at the listed price, and how far the fees are from it.
        row['total_fee_structure'] = flt(fee_structures.get(row.program_name)) * row['total_students']
        row['fee_difference'] = row['total_fee_structure'] - row['grand_total']
        row['total_collected'] = row['grand_total'] - row['total_outstanding_amount']
        row['collection_rate'] = flt(row['total_collected'] / row['grand_total'] * 100, 2) if row['grand_total'] else 0

    return columns, data


def get_enrollments_by_program(enabled=None):
    """Submitted enrollments per program, optionally only of enabled or disabled students."""
    return dict(frappe.db.sql("""
        SELECT pe.program, COUNT(*)
        FROM `tabProgram Enrollment` pe
        LEFT JOIN `tabStudent` s ON s.name = pe.student
        WHERE pe.docstatus = 1 AND (%(enabled)s IS NULL OR s.enabled = %(enabled)s)
        GROUP BY pe.program
    """, {"enabled": enabled}))


def get_fees_by_program(enabled=None):
    """Submitted fees per program, read straight from Fees so that a student enrolled
    twice in the same program is not counted twice."""
    rows = frappe.db.sql("""
        SELECT f.program, SUM(f.grand_total) AS grand_total, SUM(f.outstanding_amount) AS outstanding
        FROM `tabFees` f
        LEFT JOIN `tabStudent` s ON s.name = f.student
        WHERE f.docstatus = 1 AND (%(enabled)s IS NULL OR s.enabled = %(enabled)s)
        GROUP BY f.program
    """, {"enabled": enabled}, as_dict=True)
    return {row.program: row for row in rows}


def get_fee_structure_amounts():
    """Price of one student per program: the newest submitted fee structure."""
    return dict(frappe.get_all(
        "Fee Structure",
        filters={"docstatus": 1, "program": ("is", "set")},
        fields=["program", "total_amount"],
        order_by="creation asc",
        as_list=True
    ))
