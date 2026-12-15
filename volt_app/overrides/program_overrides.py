# volt_app/overrides/program_overrides.py
import frappe
from frappe import _
from frappe.utils import getdate, nowdate, date_diff, add_days, flt
from education.education.doctype.program.program import Program

from volt_app.schedule_utils import get_time_period


class CustomProgram(Program):
    """Extended Program with Training Center functionality"""
    



    @classmethod
    def get_search_fields(cls):
        """
        Override search fields so that everywhere Program is linked,
        it will display program_name, batch_number, program_type
        """
        return ["program_name", "batch_number", "program_type"]
    

    def validate(self):
        self.calculate_duration()
        self.update_program_status()
        self.set_time_period()
        
        self.validate_schedule_days()
        self.calculate_statistics()
    
    def calculate_duration(self):
        """حساب مدة البرنامج بالأيام تلقائياً"""
        if self.start_date and self.end_date:
            self.duration_days = date_diff(self.end_date, self.start_date) + 1
            
            if self.duration_days < 0:
                frappe.throw(_("End date cannot be before start date"))
    
    def update_program_status(self):
        """تحديث حالة البرنامج تلقائياً بناءً على التاريخ"""
        if not self.start_date or not self.end_date:
            return
        
        # لا نغير الحالة إذا كانت ملغية أو مؤجلة
        if self.program_status in ["Cancelled", "Postponed"]:
            return
        
        today = getdate(nowdate())
        start = getdate(self.start_date)
        end = getdate(self.end_date)
        
        if today < start:
            self.program_status = "Not Started"
        elif start <= today <= end:
            self.program_status = "Ongoing"
        else:
            self.program_status = "Completed"
    
    def set_time_period(self):
        """تحديد الفترة صباحي/مسائي"""
        if self.from_time:
            self.time_period = get_time_period(self.from_time)
    
    def validate_schedule_days(self):
        """التحقق من اختيار يوم واحد على الأقل"""
        days = [self.sunday, self.monday, self.tuesday, 
                self.wednesday, self.thursday, self.friday, self.saturday]
        
        if not any(days):
            frappe.throw(_("Please select at least one day of the week"))
    
    def calculate_statistics(self):
        """حساب إحصائيات البرنامج"""
        # هذا سيتم استدعاؤه من دالة منفصلة لتجنب التعارض
        pass
    
    def get_enrolled_students_count(self):
        """عدد الطلاب المسجلين"""
        return frappe.db.count("Program Enrollment", {
            "program": self.name,
            "docstatus": 1
        })
    
    def get_financial_summary(self):
        """الملخص المالي للبرنامج"""
        return get_program_statistics(self.name)


# Scheduled Functions
@frappe.whitelist()
def update_all_program_status():
    """
    تحديث حالة جميع البرامج تلقائياً - يعمل كل 10 دقائق
    Update all program statuses automatically - Runs every 10 minutes
    """
    try:
        programs = frappe.get_all("Program",
            filters={
                "program_status": ["not in", ["Cancelled", "Postponed"]]
            },
            fields=["name", "program_name", "start_date", "end_date", "program_status"]
        )

        today = getdate(nowdate())
        updated = 0
        status_changes = []

        for program in programs:
            if not program.start_date or not program.end_date:
                continue

            try:
                start = getdate(program.start_date)
                end = getdate(program.end_date)

                # Calculate new status based on dates
                new_status = None
                if today < start:
                    new_status = "Not Started"
                elif start <= today <= end:
                    new_status = "Ongoing"
                else:  # today > end
                    new_status = "Completed"

                # Only update if status has changed
                if new_status and new_status != program.program_status:
                    frappe.db.set_value("Program", program.name, "program_status", new_status, update_modified=False)
                    updated += 1
                    status_changes.append({
                        "program": program.name,
                        "program_name": program.program_name,
                        "old_status": program.program_status,
                        "new_status": new_status
                    })

            except Exception as e:
                frappe.log_error(
                    f"Error updating status for program {program.name}: {str(e)}",
                    "Program Status Update Error"
                )
                continue

        # Commit all changes at once
        if updated > 0:
            frappe.db.commit()

            # Log the changes
            log_message = f"Program Status Auto-Update: Updated {updated} program(s)\n\n"
            for change in status_changes:
                log_message += f"• {change['program_name']} ({change['program']}): {change['old_status']} → {change['new_status']}\n"

            frappe.logger().info(log_message)

        return {
            "success": True,
            "updated": updated,
            "total_programs": len(programs),
            "changes": status_changes
        }

    except Exception as e:
        frappe.log_error(
            f"Failed to update program statuses: {str(e)}\n{frappe.get_traceback()}",
            "Program Status Update Critical Error"
        )
        return {
            "success": False,
            "error": str(e)
        }

@frappe.whitelist()
def get_program_statistics(program_name):
    """جلب إحصائيات البرنامج"""
    frappe.has_permission("Program", "read", doc=program_name, throw=True)
    frappe.has_permission("Fees", "read", throw=True)

    fees = frappe.db.sql("""
        SELECT
            SUM(grand_total) AS total,
            SUM(outstanding_amount) AS outstanding,
            MAX(currency) AS currency
        FROM `tabFees`
        WHERE program = %s AND docstatus = 1
    """, program_name, as_dict=True)[0]

    expected = flt(fees.total)
    pending = flt(fees.outstanding)
    collected = expected - pending

    return {
        "program": program_name,
        "enrolled_students": frappe.db.count("Program Enrollment", {
            "program": program_name,
            "docstatus": 1
        }),
        "expected_revenue": expected,
        "total_collected": collected,
        "total_pending": pending,
        "collection_rate": flt(collected / expected * 100, 2) if expected else 0,
        "currency": fees.currency or frappe.db.get_default("currency")
    }


@frappe.whitelist()
def get_programs_by_type(program_type):
    """جلب البرامج حسب النوع مع الفلترة"""
    frappe.has_permission("Program", "read", throw=True)
    return frappe.db.sql("""
        SELECT 
            p.name,
            p.program_name,
            p.start_date,
            p.end_date,
            p.program_status,
            p.time_period,
            p.batch_number,
            COUNT(pe.name) as enrolled_students
        FROM `tabProgram` p
        LEFT JOIN `tabProgram Enrollment` pe ON pe.program = p.name AND pe.docstatus = 1
        WHERE p.program_type = %s 
        AND p.program_status NOT IN ('Cancelled', 'Completed')
        GROUP BY p.name
        ORDER BY p.start_date DESC
    """, program_type, as_dict=1)
