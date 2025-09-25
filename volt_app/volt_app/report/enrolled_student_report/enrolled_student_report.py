# -*- coding: utf-8 -*-
# Copyright (c) 2025, match systems and contributors
# For license information, please see license.txt
import frappe
from frappe import _
from frappe.utils import flt

def execute(filters=None):
    """
    Frappe Script Report: Enrolled Student Report
    """
    filters = filters or {}
    
    columns = [
        {"label": _("Student Name"), "fieldname": "student_name", "fieldtype": "Data", "width": 150},
        {"label": _("National ID"), "fieldname": "student_id", "fieldtype": "Data", "width": 120},
        {"label": _("Program Name"), "fieldname": "program_name", "fieldtype": "Data", "width": 150},
        {"label": _("Batch Number"), "fieldname": "batch_number", "fieldtype": "Data", "width": 100},
        {"label": _("Program Type"), "fieldname": "program_type", "fieldtype": "Data", "width": 120},
        {"label": _("Enrollment Date"), "fieldname": "enrollment_date", "fieldtype": "Date", "width": 100},
        {"label": _("Program Status"), "fieldname": "program_status", "fieldtype": "Data", "width": 100},
        {"label": _("Paid Amount"), "fieldname": "paid_amount", "fieldtype": "Currency", "width": 100},
        {"label": _("Pending Amount"), "fieldname": "pending_amount", "fieldtype": "Currency", "width": 100},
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
    
    where_clause = " AND ".join(sql_conditions) if sql_conditions else ""
    
    query = f"""
        SELECT
            s.student_name,
            s.student_id,
            p.program_name,
            p.batch_number,
            p.program_type,
            pe.enrollment_date,
            p.program_status,
            IFNULL(f.grand_total - f.outstanding_amount, 0) as paid_amount,
            IFNULL(f.outstanding_amount, 0) as pending_amount
        FROM `tabProgram Enrollment` pe
        JOIN `tabStudent` s ON s.name = pe.student
        JOIN `tabProgram` p ON p.name = pe.program
        LEFT JOIN `tabFees` f ON f.student = pe.student AND f.program = pe.program
        WHERE pe.docstatus = 1
        {'AND ' + where_clause if where_clause else ''}
        ORDER BY pe.enrollment_date DESC
    """
    
    data = frappe.db.sql(query, params, as_dict=True)
    
    return columns, data