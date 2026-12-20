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

            });
        }
    }
});


// Move a submitted enrollment to another program
frappe.ui.form.on('Program Enrollment', {
    refresh: function(frm) {
        if (frm.doc.docstatus === 1 && frm.perm[0] && frm.perm[0].cancel) {
            frm.add_custom_button(__('Change Program'), () => show_transfer_dialog(frm));
        }
    }
});

function show_transfer_dialog(frm) {
    const method = 'volt_app.program_transfer.';
    let details = {};

    const dialog = new frappe.ui.Dialog({
        title: __('Change Program'),
        fields: [
            {
                fieldname: 'current_program', fieldtype: 'Data', label: __('Current Program'),
                read_only: 1, default: frm.doc.program
            },
            {
                fieldname: 'program', fieldtype: 'Link', options: 'Program', label: __('New Program'),
                reqd: 1, only_select: 1,
                get_query: () => ({ filters: { name: ['!=', frm.doc.program] } }),
                onchange: load_details
            },
            { fieldname: 'info', fieldtype: 'HTML' },
            {
                fieldname: 'change_amount', fieldtype: 'Check', label: __('Change the fee amount too'), hidden: 1,
                description: __('Leave unticked to keep the amount agreed with the student.')
            },
            {
                fieldname: 'components', fieldtype: 'Table', label: __('New Fee'),
                depends_on: 'eval:doc.change_amount', in_place_edit: true, data: [],
                fields: [
                    {
                        fieldname: 'fees_category', fieldtype: 'Link', options: 'Fee Category',
                        label: __('Fees Category'), in_list_view: 1, reqd: 1, columns: 6
                    },
                    {
                        fieldname: 'amount', fieldtype: 'Currency', label: __('Amount'),
                        in_list_view: 1, reqd: 1, columns: 4
                    }
                ]
            }
        ],
        primary_action_label: __('Change Program'),
        primary_action: confirm_transfer
    });

    let loaded_program;
    function load_details() {
        const program = dialog.get_value('program');
        if (program === loaded_program) return;
        loaded_program = program;
        details = {};
        dialog.fields_dict.info.$wrapper.empty();
        dialog.set_df_property('change_amount', 'hidden', 1);
        dialog.set_value('change_amount', 0);
        if (!program) return;

        frappe.xcall(method + 'get_transfer_details', { enrollment: frm.doc.name, program }).then(r => {
            // The user may have picked another program meanwhile.
            if (program !== loaded_program) return;
            details = r;
            dialog.fields_dict.info.$wrapper.html(get_info_html(r));
            dialog.set_df_property('change_amount', 'hidden', r.can_change_amount ? 0 : 1);
            const table = dialog.fields_dict.components;
            table.df.data = r.components.map((row, i) => Object.assign({ idx: i + 1, name: `row ${i + 1}` }, row));
            table.grid.refresh();
        });
    }

    function confirm_transfer(values) {
        if (!details.program || details.program.name !== values.program) return;

        const fees = details.fees.filter(f => f.docstatus === 1);
        const old_total = fees.reduce((total, f) => total + flt(f.grand_total), 0);
        const currency = fees.length ? fees[0].currency : null;
        // Pressing Tab in the last cell adds an empty row.
        const components = values.change_amount
            ? (values.components || []).filter(row => row.fees_category || flt(row.amount))
            : null;
        if (components && !components.length) {
            frappe.msgprint(__('Enter the new fee, or untick "Change the fee amount too".'));
            return;
        }

        let message = __('Move {0} from {1} to {2}?', [frm.doc.student_name, frm.doc.program, values.program]
            .map(v => `<b>${frappe.utils.escape_html(v)}</b>`));
        if (components) {
            const new_total = components.reduce((total, row) => total + flt(row.amount), 0);
            message += '<br><br>' + __('The fee changes from {0} to {1}.',
                [old_total, new_total].map(v => `<b>${format_currency(v, currency)}</b>`));
        } else if (fees.length) {
            message += '<br><br>' + __('The fee stays {0}.', [`<b>${format_currency(old_total, currency)}</b>`]);
        }

        frappe.confirm(message, () => {
            frappe.call({
                method: method + 'transfer_enrollment',
                args: { enrollment: frm.doc.name, program: values.program, components },
                freeze: true,
                freeze_message: __('Updating...')
            }).then(r => {
                if (!r.message) return;
                dialog.hide();
                frm.reload_doc();
                frappe.show_alert({
                    message: __('Enrollment moved to {0}. Fees updated: {1}',
                        [frappe.utils.escape_html(r.message.program), r.message.fees.length]),
                    indicator: 'green'
                }, 7);
            });
        });
    }

    dialog.show();
}

function get_info_html(details) {
    const escape = frappe.utils.escape_html;
    const program = details.program;
    const rows = [
        [__('Program Status'), escape(__(program.program_status || ''))],
        [__('Start Date'), frappe.datetime.str_to_user(program.start_date) || ''],
        [__('End Date'), frappe.datetime.str_to_user(program.end_date) || ''],
        [__('Fee Structure'), details.fee_structure
            ? `${escape(details.fee_structure.name)} (${format_currency(details.fee_structure.total_amount)})`
            : __('None')]
    ];
    details.fees.forEach(fee => {
        rows.push([__('Current Fee'), `${escape(fee.name)}: ${format_currency(fee.grand_total, fee.currency)}, `
            + __('outstanding {0}', [format_currency(fee.outstanding_amount, fee.currency)])]);
    });

    const warnings = [];
    if (['Completed', 'Cancelled', 'Postponed'].includes(program.program_status)) {
        warnings.push(__('This program is {0}.', [__(program.program_status)]));
    }
    if (!details.fee_structure) {
        warnings.push(__('This program has no fee structure, so the fees keep the old one.'));
    }
    return `<table class="table table-bordered table-sm">
            ${rows.map(([label, value]) => `<tr><td class="text-muted">${label}</td><td>${value}</td></tr>`).join('')}
        </table>
        ${warnings.map(w => `<p class="text-danger">${w}</p>`).join('')}`;
}
