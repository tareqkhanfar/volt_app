// Client Script for Program
// Apply in: Customization -> Client Script
// DocType: Program
// Apply To: Form

frappe.ui.form.on('Program', {
    refresh: function(frm) {
        // إضافة أزرار مخصصة
        if (!frm.is_new()) {
            add_custom_buttons(frm);
            show_statistics(frm);
        }
        
        // تحديث الحالة عند التحديث
        if (frm.doc.start_date && frm.doc.end_date) {
            frm.trigger('update_status');
        }
    },
    
    program_type: function(frm) {
        // عند اختيار نوع البرنامج
        if (frm.doc.program_type) {
            // يمكن جلب الإعدادات الافتراضية من نوع البرنامج
            frappe.db.get_doc('Program Type', frm.doc.program_type)
                .then(doc => {
                    frappe.show_alert({
                        message: __('Program Type: ') + doc.program_type,
                        indicator: 'green'
                    });
                });
        }
    },
    
    start_date: function(frm) {
        calculate_duration(frm);
        frm.trigger('update_status');
    },
    
    end_date: function(frm) {
        calculate_duration(frm);
        frm.trigger('update_status');
    },
    
    update_status: function(frm) {
        if (frm.doc.start_date && frm.doc.end_date) {
            let today = frappe.datetime.nowdate();
            let start = frm.doc.start_date;
            let end = frm.doc.end_date;
            
            // لا نغير الحالة إذا كانت ملغية أو مؤجلة
            if (frm.doc.program_status === 'Cancelled' || frm.doc.program_status === 'Postponed') {
                return;
            }
            
            if (today < start) {
                frm.set_value('program_status', 'Not Started');
            } else if (today >= start && today <= end) {
                frm.set_value('program_status', 'Ongoing');
            } else {
                frm.set_value('program_status', 'Completed');
            }
        }
    },
    
    from_time: function(frm) {
        set_time_period(frm);
    },
    
    // أيام الأسبوع
    sunday: function(frm) { validate_schedule_days(frm); },
    monday: function(frm) { validate_schedule_days(frm); },
    tuesday: function(frm) { validate_schedule_days(frm); },
    wednesday: function(frm) { validate_schedule_days(frm); },
    thursday: function(frm) { validate_schedule_days(frm); },
    friday: function(frm) { validate_schedule_days(frm); },
    saturday: function(frm) { validate_schedule_days(frm); }
});

// دوال مساعدة
function calculate_duration(frm) {
    if (frm.doc.start_date && frm.doc.end_date) {
        let start = frappe.datetime.str_to_obj(frm.doc.start_date);
        let end = frappe.datetime.str_to_obj(frm.doc.end_date);
        let diff = frappe.datetime.get_diff(end, start) + 1;
        
        if (diff > 0) {
            frm.set_value('duration_days', diff);
        } else {
            frappe.msgprint(__('End date must be after start date'));
            frm.set_value('end_date', '');
            frm.set_value('duration_days', 0);
        }
    }
}

function set_time_period(frm) {
    if (frm.doc.from_time) {
        let time = frm.doc.from_time.split(':');
        let hour = parseInt(time[0]);
        // الوقت بيتعبّى بنظام 12 ساعة: 01:00 يعني الواحدة ظهراً
        frm.set_value('time_period', hour >= 12 || (hour >= 1 && hour <= 6) ? 'Evening' : 'Morning');
    }
}
function validate_schedule_days(frm) {
    let days = [
        frm.doc.sunday, frm.doc.monday, frm.doc.tuesday,
        frm.doc.wednesday, frm.doc.thursday, frm.doc.friday, frm.doc.saturday
    ];
    
    let selected_count = days.filter(d => d === 1).length;
    
    if (selected_count === 0) {
        frappe.msgprint(__('Please select at least one day of the week'));
    }
    
    // عرض الأيام المختارة
    let selected_days = [];
    if (frm.doc.sunday) selected_days.push('Sun');
    if (frm.doc.monday) selected_days.push('Mon');
    if (frm.doc.tuesday) selected_days.push('Tue');
    if (frm.doc.wednesday) selected_days.push('Wed');
    if (frm.doc.thursday) selected_days.push('Thu');
    if (frm.doc.friday) selected_days.push('Fri');
    if (frm.doc.saturday) selected_days.push('Sat');
    
    if (selected_days.length > 0) {
        frm.set_df_property('schedule_section', 'description', 
            '<b>Selected Days: ' + selected_days.join(', ') + '</b>');
    }

    // 🔥 حساب إجمالي الساعات
    if (frm.doc.hours_per_day) {
        let total_hours = selected_count * frm.doc.hours_per_day;
        frm.set_value('total_hours', total_hours);
    }
}


function add_custom_buttons(frm) {
    // زر عرض الطلاب المسجلين
    frm.add_custom_button(__('View Enrollments'), function() {
        frappe.set_route('List', 'Program Enrollment', {
            'program': frm.doc.name
        });
    }, __('Actions'));
    

    
    // زر طباعة كشف الطلاب
    frm.add_custom_button(__('Student List'), function() {
        generate_student_list(frm);
    }, __('Reports'));
}



// ملخص الطلاب والتحصيل أعلى شاشة البرنامج
function show_statistics(frm) {
    if (!frappe.model.can_read('Fees')) return;

    frappe.call({
        method: 'volt_app.overrides.program_overrides.get_program_statistics',
        args: { program_name: frm.doc.name },
        callback: function(r) {
            if (!r.message || r.message.program !== frm.doc.name) return;
            const stats = r.message;
            const money = (v) => format_currency(v, stats.currency);
            const parts = [
                __('Enrolled Students') + ': <b>' + stats.enrolled_students + '</b>',
                __('Grand Total') + ': <b>' + money(stats.expected_revenue) + '</b>',
                __('Total Collected') + ': <b>' + money(stats.total_collected) + '</b>',
                __('Outstanding Amount') + ': <b>' + money(stats.total_pending) + '</b>'
            ];
            frm.set_intro('');
            frm.set_intro(parts.join(' &nbsp;|&nbsp; '), stats.total_pending > 0 ? 'orange' : 'green');
        }
    });
}


function generate_student_list(frm) {
    // فتح قائمة الطلاب مع الفلترة
    frappe.set_route('List', 'Program Enrollment', {
        'program': frm.doc.name
    });
}


frappe.ui.form.on('Program', {
    onload: function(frm) {
        // جعل الحقل program_title_name غير قابل للتعديل
        frm.set_df_property('program_title_name', 'read_only', 1);
    }
});
frappe.ui.form.on('Program', {
    program_name: function(frm) {
        update_program_title(frm);
    },
    batch_number: function(frm) {
        update_program_title(frm);
    }
});

function update_program_title(frm) {
    if(frm.doc.program_name && frm.doc.batch_number){
        frm.set_value('program_title_name', frm.doc.program_name + '/' + frm.doc.batch_number);
    } else {
        frm.set_value('program_title_name', '');
    }
}
