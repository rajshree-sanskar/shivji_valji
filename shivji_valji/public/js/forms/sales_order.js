frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.docstatus === 2) return;
		const invoiced = (frm.doc.custom_billing_schedule || []).some((r) => r.invoiced);
		if (!invoiced) {
			frm.add_custom_button(__("Generate Billing Schedule"), () => {
				if (!frm.doc.payment_terms_template) return frappe.msgprint(__("Select a Payment Terms Template (Terms tab) first."));
				frappe.call({ method: "shivji_valji.billing.generate_schedule", args: { sales_order: frm.doc.name }, freeze: true }).then((r) => {
					frappe.show_alert({ message: __("{0} billing milestones created", [r.message]), indicator: "green" });
					frm.reload_doc();
				});
			}, __("Billing"));
		}
		frm.add_custom_button(__("Contract Billing Schedule report"), () => frappe.set_route("query-report", "Contract Billing Schedule", { sales_order: frm.doc.name }), __("Billing"));
	},
});
