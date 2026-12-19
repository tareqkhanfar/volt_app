# -*- coding: utf-8 -*-
# Copyright (c) 2025, match systems and contributors
# For license information, please see license.txt
import frappe
from frappe import _
from frappe.utils import flt
from collections import defaultdict

def execute(filters=None):
    """
    Frappe Script Report: Enrolled Student Report
    """
    filters = filters or {}
    
    columns = [
        {"label": _("Student"), "fieldname": "student", "fieldtype": "Link", "options": "Student", "width": 120},
        {"label": _("Student Name"), "fieldname": "student_name", "fieldtype": "Data", "width": 150},
        {"label": _("National ID"), "fieldname": "student_id", "fieldtype": "Data", "width": 120},
        {"label": _("Program"), "fieldname": "program", "fieldtype": "Link", "options": "Program", "width": 120},
        {"label": _("Program Name"), "fieldname": "program_name", "fieldtype": "Data", "width": 150},
        {"label": _("Batch Number"), "fieldname": "batch_number", "fieldtype": "Data", "width": 100},
        {"label": _("Program Type"), "fieldname": "program_type", "fieldtype": "Data", "width": 120},
        {"label": _("Enrollment Date"), "fieldname": "enrollment_date", "fieldtype": "Date", "width": 100},
        {"label": _("Program Status"), "fieldname": "program_status", "fieldtype": "Data", "width": 100},
        {"label": _("Grand Total"), "fieldname": "grand_total", "fieldtype": "Currency", "width": 100},
        {"label": _("Paid Amount"), "fieldname": "paid_amount", "fieldtype": "Currency", "width": 100},
        {"label": _("Outstanding Amount"), "fieldname": "outstanding_amount", "fieldtype": "Currency", "width": 100},
    ]
    
    # Build SQL conditions and parameters
    sql_conditions = []
    params = []
    
    if filters.get("program_name"):
        sql_conditions.append("p.name = %s")
        params.append(filters.get("program_name"))
    if filters.get("program_type"):
        sql_conditions.append("p.program_type = %s")
        params.append(filters.get("program_type"))
    if filters.get("enrollment_date_from"):
        sql_conditions.append("pe.enrollment_date >= %s")
        params.append(filters.get("enrollment_date_from"))
    if filters.get("enrollment_date_to"):
        sql_conditions.append("pe.enrollment_date <= %s")
        params.append(filters.get("enrollment_date_to"))
    if filters.get("program_status"):
        sql_conditions.append("p.program_status = %s")
        params.append(filters.get("program_status"))
    if filters.get("batch_number"):
        sql_conditions.append("p.batch_number LIKE %s")
        params.append(f"%{filters.get('batch_number')}%")
    if filters.get("student_status") in ("Enabled", "Disabled"):
        sql_conditions.append("s.enabled = %s")
        params.append(1 if filters.get("student_status") == "Enabled" else 0)
    
    where_clause = " AND ".join(sql_conditions) if sql_conditions else ""
    
    query = f"""
        SELECT
            s.name as student,
            s.student_name,
            s.student_id,
            p.name as program,
            p.program_name,
            p.batch_number,
            p.program_type,
            pe.enrollment_date,
            p.program_status,
            SUM(IFNULL(f.grand_total, 0)) as grand_total,
            SUM(IFNULL(f.grand_total - f.outstanding_amount, 0)) as paid_amount,
            SUM(IFNULL(f.outstanding_amount, 0)) as outstanding_amount
        FROM `tabProgram Enrollment` pe
        JOIN `tabStudent` s ON s.name = pe.student
        JOIN `tabProgram` p ON p.name = pe.program
        LEFT JOIN `tabFees` f ON f.program_enrollment = pe.name AND f.docstatus = 1
        WHERE pe.docstatus = 1
        {'AND ' + where_clause if where_clause else ''}
        GROUP BY pe.name
        ORDER BY pe.enrollment_date DESC
    """
    
    data = frappe.db.sql(query, params, as_dict=True)
    
    # Compute summary statistics
    unique_students = len(set(d['student'] for d in data))
    total_enrollments = len(data)
    
    student_programs = defaultdict(set)
    for d in data:
        student_programs[d['student']].add(d['program'])
    
    multi_program_students = sum(1 for programs in student_programs.values() if len(programs) > 1)
    
    message = _(
        "Total Unique Students: {0}\n"
        "Total Program Enrollments: {1}\n"
        "Students Enrolled in More Than One Program: {2}"
    ).format(unique_students, total_enrollments, multi_program_students)
    
    return columns, data, message