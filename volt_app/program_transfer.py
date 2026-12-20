"""Move a submitted Program Enrollment to another program, with everything linked to it."""

import frappe
from frappe import _
from frappe.utils import flt, fmt_money

from erpnext.accounts.general_ledger import make_reverse_gl_entries


@frappe.whitelist()
def get_transfer_details(enrollment, program=None):
    """What the transfer dialog shows: the chosen program, its price and the fees of the enrollment."""
    doc = frappe.get_doc("Program Enrollment", enrollment)
    doc.check_permission("cancel")

    fees = get_fees(doc.name)
    submitted = [fee for fee in fees if fee.docstatus == 1]
    details = {
        "fees": fees,
        # With several fees there is no telling which one the new price belongs to.
        "can_change_amount": len(submitted) == 1 and bool(frappe.has_permission("Fees", "cancel", submitted[0].name)),
    }

    if program:
        frappe.has_permission("Program", "read", doc=program, throw=True)
        structure = get_fee_structure(program)
        details["program"] = frappe.db.get_value(
            "Program", program, ["name", "program_type", "program_status", "start_date", "end_date"], as_dict=True
        )
        details["fee_structure"] = structure
        source = ("Fee Structure", structure.name) if structure else ("Fees", submitted[0].name if submitted else None)
        details["components"] = frappe.get_all(
            "Fee Component",
            filters={"parenttype": source[0], "parent": source[1]},
            fields=["fees_category", "description", "amount"],
            order_by="idx",
        )

    return details


@frappe.whitelist(methods=["POST"])
def transfer_enrollment(enrollment, program, components=None):
    """Move the enrollment to `program`. The fee keeps its agreed amount unless `components` are given."""
    doc = frappe.get_doc("Program Enrollment", enrollment, for_update=True)
    # Same authority as doing it by hand: cancelling the enrollment and making a new one.
    doc.check_permission("cancel")
    frappe.has_permission("Program", "read", doc=program, throw=True)

    old_program = doc.program
    validate_transfer(doc, program)

    structure = get_fee_structure(program)
    fees = get_fees(doc.name)
    # The browser sends null as an empty string; an empty list is a mistake and is refused below.
    components = frappe.parse_json(components) if components else None

    update_enrollment(doc, program, structure)
    for fee in fees:
        values = {"program": program}
        if structure:
            values["fee_structure"] = structure.name
        frappe.get_doc("Fees", fee.name).db_set(values)

    amount_change = change_fee_amount(fees, components) if components is not None else None
    applicant = update_applicant(doc.student, old_program, program)

    note = _("Program changed from {0} to {1}").format(frappe.bold(old_program), frappe.bold(program))
    if amount_change:
        note += "<br>" + _("Fee amount changed from {0} to {1}").format(*amount_change)
    doc.add_comment("Info", note)
    for fee in fees:
        frappe.get_doc("Fees", fee.name).add_comment("Info", note)

    return {
        "old_program": old_program,
        "program": program,
        "fees": [fee.name for fee in fees],
        "fee_structure": structure.name if structure else None,
        "amount_change": amount_change,
        "applicant": applicant,
    }


def validate_transfer(doc, program):
    if doc.docstatus != 1:
        frappe.throw(_("Only a submitted enrollment can be transferred."))
    if doc.program == program:
        frappe.throw(_("The student is already in program {0}.").format(frappe.bold(program)))

    duplicate = frappe.db.get_value(
        "Program Enrollment",
        {
            "student": doc.student,
            "program": program,
            "academic_year": doc.academic_year,
            "docstatus": ("<", 2),
            "name": ("!=", doc.name),
        },
    )
    if duplicate:
        frappe.throw(
            _("The student is already enrolled in program {0}: {1}").format(
                frappe.bold(program), frappe.utils.get_link_to_form("Program Enrollment", duplicate)
            )
        )


def update_enrollment(doc, program, structure):
    doc.program = program
    for row in doc.fees:
        if structure:
            row.fee_structure = structure.name
            row.amount = structure.total_amount

    doc.set("courses", [])
    doc.extend("courses", doc.get_courses())
    # `program` and `fees` are locked on a submitted enrollment; this is the one place that may change them.
    doc.flags.ignore_validate_update_after_submit = True
    doc.save()

    courses = [row.course for row in doc.courses]
    for row in frappe.get_all(
        "Course Enrollment", filters={"program_enrollment": doc.name}, fields=["name", "course"]
    ):
        if row.course in courses:
            frappe.db.set_value("Course Enrollment", row.name, "program", program)
        elif not frappe.db.exists("Course Activity", {"enrollment": row.name}):
            # Courses the student has already worked on are kept as their record.
            frappe.delete_doc("Course Enrollment", row.name, ignore_permissions=True)
    doc.create_course_enrollments()


def change_fee_amount(fees, components):
    """Give the submitted fee new components and post it again. Payments stay allocated to it."""
    submitted = [fee for fee in fees if fee.docstatus == 1]
    if len(submitted) != 1:
        frappe.throw(_("The fee amount can only be changed when the enrollment has exactly one submitted fee."))

    fee = frappe.get_doc("Fees", submitted[0].name, for_update=True)
    fee.check_permission("cancel")

    old_total, paid = flt(fee.grand_total), flt(fee.grand_total) - flt(fee.outstanding_amount)
    precision = fee.precision("grand_total")

    fee.set("components", [])
    for row in components:
        if not row.get("fees_category") or flt(row.get("amount")) < 0:
            frappe.throw(_("Every fee row needs a category and an amount that is not negative."))
        fee.append(
            "components",
            {
                "fees_category": row.get("fees_category"),
                "description": row.get("description"),
                "amount": flt(row.get("amount"), precision),
            },
        )
    fee.calculate_total()

    new_total = flt(fee.grand_total, precision)
    if new_total <= 0:
        frappe.throw(_("The new fee amount must be more than zero."))
    if new_total < flt(paid, precision):
        frappe.throw(
            _("The new fee amount {0} is less than what was already paid, {1}.").format(
                fmt_money(new_total, currency=fee.currency), fmt_money(paid, currency=fee.currency)
            )
        )

    fee.outstanding_amount = new_total - paid
    fee.flags.ignore_validate_update_after_submit = True
    fee.save(ignore_permissions=True)

    if new_total != flt(old_total, precision):
        make_reverse_gl_entries(voucher_type="Fees", voucher_no=fee.name, update_outstanding="No")
        fee.make_gl_entries()

    return fmt_money(old_total, currency=fee.currency), fmt_money(new_total, currency=fee.currency)


def update_applicant(student, old_program, program):
    """The application the student came from, if it was for the program they are leaving."""
    applicant = frappe.db.get_value("Student", student, "student_applicant")
    if applicant and frappe.db.get_value("Student Applicant", applicant, "program") == old_program:
        frappe.get_doc("Student Applicant", applicant).db_set("program", program)
        return applicant


def get_fees(enrollment):
    return frappe.get_all(
        "Fees",
        filters={"program_enrollment": enrollment, "docstatus": ("<", 2)},
        fields=["name", "docstatus", "grand_total", "outstanding_amount", "currency"],
        order_by="creation",
    )


def get_fee_structure(program):
    """The newest submitted fee structure of the program."""
    structures = frappe.get_all(
        "Fee Structure",
        filters={"program": program, "docstatus": 1},
        fields=["name", "total_amount"],
        order_by="creation desc",
        limit=1,
    )
    return structures[0] if structures else None
