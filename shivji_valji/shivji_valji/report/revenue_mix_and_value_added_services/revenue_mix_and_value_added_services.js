frappe.query_reports["Revenue Mix and Value-added Services"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: []};
