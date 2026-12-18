frappe.query_reports["Renewal Metrics"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: []};
