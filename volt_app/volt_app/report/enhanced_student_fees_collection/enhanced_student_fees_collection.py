# Copyright (c) 2025, match systems and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt, getdate, fmt_money

def execute(filters=None):
    columns = get_columns(filters)
    data = get_data(filters)
    chart = get_chart_data(data, filters)
    
    return columns, data, None, chart

def get_columns(filters):
    columns = [
        {
            "label": _("Fees ID"),
            "fieldname": "name",
            "fieldtype": "Link",
            "options": "Fees",
            "width": 130
        },
        {
            "label": _("Student"),
            "fieldname": "student",
            "fieldtype": "Link",
            "options": "Student",
            "width": 120
        },
        {
            "label": _("Student Name"),
            "fieldname": "student_name",
            "fieldtype": "Data",
            "width": 150
        },
        {
            "label": _("Student Mobile"),
            "fieldname": "student_mobile",
            "fieldtype": "Data",
            "width": 120
        },
        {
            "label": _("Guardian"),
            "fieldname": "guardian",
            "fieldtype": "Link",
            "options": "Guardian",
            "width": 120
        },
        {
            "label": _("Guardian Name"),
            "fieldname": "guardian_name",
            "fieldtype": "Data",
            "width": 130
        },
        {
            "label": _("Guardian Mobile"),
            "fieldname": "guardian_mobile",
            "fieldtype": "Data",
            "width": 120
        },
        {
            "label": _("Program"),
            "fieldname": "program",
            "fieldtype": "Link",
            "options": "Program",
            "width": 120
        },
        {
            "label": _("Academic Year"),
            "fieldname": "academic_year",
            "fieldtype": "Link",
            "options": "Academic Year",
            "width": 100
        },
        {
            "label": _("Academic Term"),
            "fieldname": "academic_term",
            "fieldtype": "Link",
            "options": "Academic Term",
            "width": 120
        },
        {
            "label": _("Fee Structure"),
            "fieldname": "fee_structure",
            "fieldtype": "Link",
            "options": "Fee Structure",
            "width": 150
        },
        {
            "label": _("Due Date"),
            "fieldname": "due_date",
            "fieldtype": "Date",
            "width": 100
        },
        {
            "label": _("Grand Total"),
            "fieldname": "grand_total",
            "fieldtype": "Currency",
            "width": 120
        },
        {
            "label": _("Paid Amount"),
            "fieldname": "paid_amount",
            "fieldtype": "Currency",
            "width": 120
        },
        {
            "label": _("Outstanding Amount"),
            "fieldname": "outstanding_amount",
            "fieldtype": "Currency",
            "width": 130
        },
        {
            "label": _("Last Payment Date"),
            "fieldname": "last_payment_date",
            "fieldtype": "Date",
            "width": 120
        },
        {
            "label": _("Last Payment Amount"),
            "fieldname": "last_payment_amount",
            "fieldtype": "Currency",
            "width": 140
        },
        {
            "label": _("Last Payment Voucher"),
            "fieldname": "last_payment_voucher",
            "fieldtype": "Link",
            "options": "Payment Entry",
            "width": 160
        },
        {
            "label": _("Company"),
            "fieldname": "company",
            "fieldtype": "Link",
            "options": "Company",
            "width": 120
        }
    ]
    
    return columns

def get_data(filters):
    conditions = get_conditions(filters)
    
    # Main query to get fees with student and guardian info
    # Calculate paid_amount from Payment Entry Reference
    query = """
        SELECT
            f.name,
            f.student,
            f.student_name,
            f.program,
            f.academic_year,
            f.academic_term,
            f.fee_structure,
            f.due_date,
            f.grand_total,
            f.outstanding_amount,
            f.company,
            s.student_mobile_number as student_mobile,
            sg.guardian,
            sg.guardian_name,
            g.mobile_number as guardian_mobile,
            COALESCE(
                (SELECT SUM(per.allocated_amount)
                 FROM `tabPayment Entry Reference` per
                 INNER JOIN `tabPayment Entry` pe ON per.parent = pe.name
                 WHERE per.reference_doctype = 'Fees'
                 AND per.reference_name = f.name
                 AND pe.docstatus = 1), 0
            ) as paid_amount
        FROM
            `tabFees` f
        LEFT JOIN
            `tabStudent` s ON f.student = s.name
        LEFT JOIN
            `tabStudent Guardian` sg ON s.name = sg.parent AND sg.idx = 1
        LEFT JOIN
            `tabGuardian` g ON sg.guardian = g.name
        WHERE
            f.docstatus = 1
            {conditions}
        ORDER BY
            f.due_date DESC, f.creation DESC
    """.format(conditions=conditions)
    
    data = frappe.db.sql(query, filters, as_dict=1)
    
    # Get latest payment for each fee
    for row in data:
        payment_info = get_latest_payment(row.name)
        if payment_info:
            row.update(payment_info)
        else:
            row.last_payment_date = None
            row.last_payment_amount = 0
            row.last_payment_voucher = None
    
    return data

def get_latest_payment(fees_name):
    """Get the latest payment entry for a specific fee"""
    payment = frappe.db.sql("""
        SELECT
            pe.name as last_payment_voucher,
            pe.posting_date as last_payment_date,
            per.allocated_amount as last_payment_amount
        FROM
            `tabPayment Entry Reference` per
        INNER JOIN
            `tabPayment Entry` pe ON per.parent = pe.name
        WHERE
            per.reference_doctype = 'Fees'
            AND per.reference_name = %(fees_name)s
            AND pe.docstatus = 1
        ORDER BY
            pe.posting_date DESC, pe.creation DESC
        LIMIT 1
    """, {"fees_name": fees_name}, as_dict=1)
    
    return payment[0] if payment else None

def get_conditions(filters):
    conditions = []
    
    if filters.get("academic_year"):
        conditions.append("f.academic_year = %(academic_year)s")
    
    if filters.get("academic_term"):
        conditions.append("f.academic_term = %(academic_term)s")
    
    if filters.get("student"):
        conditions.append("f.student = %(student)s")
    
    if filters.get("program"):
        conditions.append("f.program = %(program)s")
    
    if filters.get("student_group"):
        conditions.append("""
            f.student IN (
                SELECT student FROM `tabStudent Group Student`
                WHERE parent = %(student_group)s
            )
        """)
    
    if filters.get("fee_structure"):
        conditions.append("f.fee_structure = %(fee_structure)s")
    
    if filters.get("outstanding_amount"):
        if filters.outstanding_amount == "Has Outstanding":
            conditions.append("f.outstanding_amount > 0")
        elif filters.outstanding_amount == "Fully Paid":
            conditions.append("f.outstanding_amount = 0")
    
    if filters.get("from_date"):
        conditions.append("f.due_date >= %(from_date)s")
    
    if filters.get("to_date"):
        conditions.append("f.due_date <= %(to_date)s")
    
    if filters.get("company"):
        conditions.append("f.company = %(company)s")
    
    return " AND " + " AND ".join(conditions) if conditions else ""

def get_chart_data(data, filters):
    """Generate chart data for visualization"""
    if not data:
        return None
    
    # Calculate totals
    total_fees = sum(flt(row.get("grand_total", 0)) for row in data)
    total_paid = sum(flt(row.get("paid_amount", 0)) for row in data)
    total_outstanding = sum(flt(row.get("outstanding_amount", 0)) for row in data)
    
    chart = {
        "data": {
            "labels": [_("Total Fees"), _("Paid Amount"), _("Outstanding")],
            "datasets": [
                {
                    "name": _("Amount"),
                    "values": [total_fees, total_paid, total_outstanding]
                }
            ]
        },
        "type": "bar",
        "colors": ["#4285F4", "#0F9D58", "#DB4437"],
        "barOptions": {
            "stacked": 0
        }
    }
    
    return chart