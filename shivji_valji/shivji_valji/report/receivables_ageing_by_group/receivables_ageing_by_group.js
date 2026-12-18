frappe.query_reports["Receivables Ageing by Group"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{"fieldname": "group_by", "label": "Group By", "fieldtype": "Select", "options": "Client Group\nPlant\nContract\nOwner", "default": "Client Group"}]};
