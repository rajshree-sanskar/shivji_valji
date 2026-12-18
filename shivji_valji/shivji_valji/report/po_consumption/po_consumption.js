frappe.query_reports["PO Consumption"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: []};
