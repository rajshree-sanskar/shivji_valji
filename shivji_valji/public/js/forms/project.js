// Project: cost lines and the documents behind them live in the standard Costing tab.
frappe.ui.form.on("Project", {
	refresh(frm) {
		if (frm.is_new()) return;
		if ((frm.doc.custom_cost_lines || []).length) {
			frm.add_custom_button(__("Refresh Actuals"), () =>
				frappe.call({ method: "shivji_valji.projects.refresh_project", args: { name: frm.doc.name }, freeze: true }).then(() => frm.reload_doc())
			, __("Cost Tracking"));
		}
		frm.add_custom_button(__("Estimated vs Actual report"), () => frappe.set_route("query-report", "Estimated vs Actual Cost", { project: frm.doc.name }), __("Cost Tracking"));
		frm.add_custom_button(__("KPI Tracker"), () => frappe.set_route("query-report", "Project KPI Tracker", { project: frm.doc.name }), __("Cost Tracking"));
		render_transactions(frm);
	},
});

function render_transactions(frm) {
	const f = frm.fields_dict.custom_txn;
	if (!f) return;
	frappe.call({ method: "shivji_valji.projects.cost_transactions", args: { project: frm.doc.name } }).then((r) => {
		const rows = r.message || [];
		const c = (v) => format_currency(flt(v), "INR", 0);
		const link = (dt, n) => `<a href="/desk/${frappe.router.slug(dt)}/${encodeURIComponent(n)}">${frappe.utils.escape_html(n)}</a>`;
		if (!rows.length) {
			f.$wrapper.html(`<div class="text-muted" style="padding:6px 0">No purchase bills, timesheets or expense claims are tagged to this project yet. Select this project on the document to see it here.</div>`);
			return;
		}
		const heads = {};
		rows.forEach((x) => { heads[x.head] = (heads[x.head] || 0) + flt(x.amt); });
		const total = rows.reduce((s, x) => s + flt(x.amt), 0);
		const chips = Object.entries(heads).map(([h, v]) => `<span style="display:inline-block;margin:0 8px 6px 0;padding:2px 9px;border:1px solid #e5e7eb;border-radius:12px;background:#fafafa;font-size:12px">${__(h)} <b>${c(v)}</b></span>`).join("");
		const body = rows.map((x) => `<tr>
			<td style="white-space:nowrap">${frappe.datetime.str_to_user(x.d)}</td>
			<td>${__(x.head)}</td>
			<td>${__(x.dt)}</td>
			<td>${link(x.dt, x.doc)}</td>
			<td>${frappe.utils.escape_html(x.party || "")}</td>
			<td>${frappe.utils.escape_html(x.note || "")}</td>
			<td style="text-align:right">${format_number(flt(x.qty), null, 2)}</td>
			<td style="text-align:right">${c(x.amt)}</td></tr>`).join("");
		f.$wrapper.html(`<div style="font-size:12.5px">
			<div style="max-height:360px;overflow:auto"><table class="table table-bordered" style="margin:0">
			<thead><tr><th>${__("Date")}</th><th>${__("Cost Head")}</th><th>${__("Document")}</th><th>${__("ID")}</th><th>${__("Party / Employee")}</th><th>${__("Details")}</th><th style="text-align:right">${__("Qty")}</th><th style="text-align:right">${__("Amount")}</th></tr></thead>
			<tbody>${body}</tbody></table></div></div>`);
	});
}
