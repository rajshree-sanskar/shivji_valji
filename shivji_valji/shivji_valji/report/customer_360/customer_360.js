frappe.query_reports["Customer 360"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{ fieldname: "customer", label: "Client", fieldtype: "Link", options: "Customer" }],
};
