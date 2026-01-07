# volt_app/overrides/program_overrides.py
import frappe
from frappe import _
from frappe.utils import getdate, nowdate, date_diff, add_days, flt
from education.education.doctype.program.program import Program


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
            hour = int(str(self.from_time).split(':')[0])
            self.time_period = "Morning" if hour < 12 else "Evening"
    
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
        enrollments = frappe.db.sql("""
            SELECT 
                COUNT(*) as total_students,
                SUM(pe.paid_amount) as total_collected,
                SUM(pe.grand_total - pe.paid_amount) as total_pending
            FROM `tabProgram Enrollment` pe
            WHERE pe.program = %s AND pe.docstatus = 1
        """, self.name, as_dict=1)[0]
        
        return enrollments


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
    program = frappe.get_doc("Program", program_name)
    
    # عدد الطلاب المسجلين
    enrolled_students = frappe.db.count("Program Enrollment", {
        "program": program_name,
        "docstatus": 1
    })
    
    # المعلومات المالية
    financial_data = frappe.db.sql("""
        SELECT 
            COUNT(DISTINCT pe.student) as total_students,
            SUM(CASE 
                WHEN fs.total_amount IS NOT NULL 
                THEN fs.total_amount 
                ELSE 0 
            END) as expected_revenue,
            SUM(CASE 
                WHEN f.paid_amount IS NOT NULL 
                THEN f.paid_amount 
                ELSE 0 
            END) as total_collected,
            SUM(CASE 
                WHEN (fs.total_amount - f.paid_amount) > 0 
                THEN (fs.total_amount - f.paid_amount) 
                ELSE 0 
            END) as total_pending
        FROM `tabProgram Enrollment` pe
        LEFT JOIN `tabFees` f 
            ON f.student = pe.student AND f.program = pe.program
        LEFT JOIN `tabFee Structure` fs 
            ON fs.name = f.fee_structure
        WHERE pe.program = %s AND pe.docstatus = 1
    """, program_name, as_dict=1)[0]
    
    # نسبة التحصيل
    collection_rate = 0
    if financial_data.expected_revenue:
        collection_rate = (financial_data.total_collected / financial_data.expected_revenue) * 100
    
    return {
        "enrolled_students": enrolled_students,
        "expected_revenue": financial_data.expected_revenue or 0,
        "total_collected": financial_data.total_collected or 0,
        "total_pending": financial_data.total_pending or 0,
        "collection_rate": collection_rate
    }


@frappe.whitelist()
def get_programs_by_type(program_type):
    """جلب البرامج حسب النوع مع الفلترة"""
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
