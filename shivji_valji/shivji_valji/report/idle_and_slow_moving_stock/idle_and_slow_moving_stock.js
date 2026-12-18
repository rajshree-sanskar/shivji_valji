frappe.query_reports["Idle and Slow Moving Stock"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{"fieldname": "min_days", "label": "Idle for at least (days)", "fieldtype": "Int", "default": "0"}]};
