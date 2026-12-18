frappe.query_reports["Repeat Business Benchmark"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: []};
