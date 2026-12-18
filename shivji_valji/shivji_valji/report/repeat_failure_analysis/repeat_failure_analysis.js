frappe.query_reports["Repeat Failure Analysis"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{"fieldname": "by", "label": "Analyse By", "fieldtype": "Select", "options": "Design (Shed Type)\nClient\nSite Condition (State)\nCause", "default": "Design (Shed Type)"}]};
