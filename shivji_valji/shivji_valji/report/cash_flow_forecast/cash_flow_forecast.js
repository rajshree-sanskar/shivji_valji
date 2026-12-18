frappe.query_reports["Cash Flow Forecast"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{"fieldname": "scenario", "label": "Scenario", "fieldtype": "Link", "options": "Forecast Scenario"}]};
