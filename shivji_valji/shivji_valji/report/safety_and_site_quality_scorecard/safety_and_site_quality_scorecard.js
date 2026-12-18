frappe.query_reports["Safety and Site Quality Scorecard"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: []};
