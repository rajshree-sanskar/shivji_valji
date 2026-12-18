frappe.query_reports["Portfolio Analysis"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{"fieldname": "by", "label": "Analyse By", "fieldtype": "Select", "options": "Vertical (Item Group)\nSize\nIndustry\nClient\nRegion\nSeason", "default": "Vertical (Item Group)"}]};
