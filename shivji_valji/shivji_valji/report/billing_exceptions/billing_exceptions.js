frappe.query_reports["Billing Exceptions"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{"fieldname": "month", "label": "Month (YYYY-MM)", "fieldtype": "Data"}]};
