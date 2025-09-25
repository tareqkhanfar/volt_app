frappe.ui.form.on('Program Enrollment', {
    program: function(frm) {
        if (frm.doc.program) {
            frappe.db.get_doc('Program', frm.doc.program).then(program => {
                
                // تحقق من صلاحية التسجيل
                let today = frappe.datetime.nowdate();
                if (program.end_date && today > program.end_date) {
                    frappe.msgprint({
                        title: __('Admission Rejected'),
                        message: __('This program has already ended on {0}. Admission is not allowed.', [program.end_date]),
                        indicator: 'red'
                    });
                    frm.set_value('program', ''); // مسح البرنامج
                    return;
                }

                // طباعة التفاصيل على الشاشة
                let info = `
                    <b>Program:</b> ${program.program_name}<br>
                    <b>Type:</b> ${program.program_type}<br>
                    <b>Status:</b> ${program.program_status}<br>
                    <b>Start Date:</b> ${program.start_date}<br>
                    <b>End Date:</b> ${program.end_date}<br>
                    <b>Total Hours:</b> ${program.total_hours || 0}
                `;
                
                frappe.msgprint({
                    title: __('Program Information'),
                    message: info,
                    indicator: 'green'
                });

                // بإمكانك كمان تعمل set_value لبعض الحقول
                frm.set_value('program_type', program.program_type);
                frm.set_value('program_status', program.program_status);
            });
        }
    }
});
