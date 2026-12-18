frappe.query_reports["Daily Cost Tracker"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{"fieldname": "shed", "label": "Shed", "fieldtype": "Link", "options": "Shed"}, {"fieldname": "plant", "label": "Plant", "fieldtype": "Link", "options": "Client Plant"}, {"fieldname": "from_date", "label": "From Date", "fieldtype": "Date"}]};
