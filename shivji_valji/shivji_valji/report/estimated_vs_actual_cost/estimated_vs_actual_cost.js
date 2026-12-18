frappe.query_reports["Estimated vs Actual Cost"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" }],
};
