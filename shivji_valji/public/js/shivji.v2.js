// Shivji Valji - shared report presentation: status pills, red negatives, inline bars for percentages.
(function () {
	const GOOD = /^(green|safe|healthy|excellent|prompt|low|within|on target|accepted|paid|ok|won|live|running|complete|signed|closed|kept|approved)/i;
	const WARN = /^(amber|watch|needs attention|medium|average|near|pending|open|in progress|extension|due soon|planned|draft|submitted|prepared|rescheduled|partial)/i;
	const BAD = /^(red|high|over|overdue|slow|idle|critical|rejected|lost|broken|risk|concentration|under-billed|no invoice|not ok|issue|single)/i;
	const TEXTCOLS = /(status|rating|health|verdict|risk|flag|issue|note|result|stage)$/i;
	const pill = (txt, c) => `<span style="display:inline-flex;align-items:center;gap:6px;padding:1px 9px;border-radius:10px;font-size:11.5px;font-weight:500;background:#f3f4f6;color:#374151"><i style="width:6px;height:6px;border-radius:50%;background:${c[1]}"></i>${frappe.utils.escape_html(txt)}</span>`;
	window.sv_fmt = function (value, row, column, data, default_formatter) {
		let out = default_formatter(value, row, column, data);
		try {
			const f = column.fieldname || "";
			if (typeof value === "string" && value && TEXTCOLS.test(f) && column.fieldtype === "Data") {
				if (BAD.test(value)) return pill(value, ["", "#b5534a"]);
				if (GOOD.test(value)) return pill(value, ["", "#8a8f98"]);
				if (WARN.test(value)) return pill(value, ["", "#f7931e"]);
				return out;
			}
			if (column.fieldtype === "Percent" && value != null && value !== "") {
				const v = Math.max(0, Math.min(100, flt(value)));
				return `<div style="display:flex;align-items:center;gap:6px;justify-content:flex-end"><span style="flex:1;max-width:54px;height:5px;background:#eceef0;border-radius:3px;overflow:hidden"><i style="display:block;height:100%;width:${v}%;background:#5c636e"></i></span><span>${flt(value).toFixed(1)}%</span></div>`;
			}
			if ((column.fieldtype === "Currency" || column.fieldtype === "Float") && flt(value) < 0) {
				return `<span style="color:#b5534a">${out}</span>`;
			}
		} catch (e) {}
		return out;
	};
})();
