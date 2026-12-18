frappe.query_reports["My Work"] = {
	formatter: (value, row, column, data, default_formatter) => {
		let out = window.sv_fmt(value, row, column, data, default_formatter);
		if (column.fieldname === "task_status" && value) {
			const bg = /^Delayed/.test(value) ? "#f7931e" : /^Due today/.test(value) ? "#fde9cf" : "#eceef0";
			const fg = /^Delayed/.test(value) ? "#fff" : "#374151";
			return `<span style="padding:1px 10px;border-radius:10px;font-size:11.5px;font-weight:500;background:${bg};color:${fg}">${frappe.utils.escape_html(value)}</span>`;
		}
		return out;
	},
	after_datatable_render: (dt) => window.sv_cols_hook(dt),
	filters: [],
};
