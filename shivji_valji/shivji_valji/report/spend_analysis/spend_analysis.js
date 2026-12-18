frappe.query_reports["Spend Analysis"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{"fieldname": "by", "label": "Analyse By", "fieldtype": "Select", "options": "Category\nSite / Shed\nVendor", "default": "Category"}]};
