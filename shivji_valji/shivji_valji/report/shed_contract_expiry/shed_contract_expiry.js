frappe.query_reports["Shed Contract Expiry"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{ fieldname: "within_days", label: "Ending within (days)", fieldtype: "Int" }],
};
