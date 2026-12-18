frappe.query_reports["Project KPI Tracker"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
		{ fieldname: "shed", label: __("Shed"), fieldtype: "Link", options: "Shed" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nOn track\nWatch\nOver" },
	],
};
