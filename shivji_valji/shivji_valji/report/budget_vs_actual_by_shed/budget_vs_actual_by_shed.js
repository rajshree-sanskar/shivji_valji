frappe.query_reports["Budget vs Actual by Shed"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: []};
