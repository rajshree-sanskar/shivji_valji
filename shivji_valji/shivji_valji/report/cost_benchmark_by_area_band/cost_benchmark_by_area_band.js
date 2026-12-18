frappe.query_reports["Cost Benchmark by Area Band"] = {
	formatter: window.sv_fmt,
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [
		{ fieldname: "cost_head", label: __("Cost Head"), fieldtype: "Select", options: ["", "Labour", "Transport", "Material", "Equipment Hire", "Site Expenses"].join("\n") },
	],
};
