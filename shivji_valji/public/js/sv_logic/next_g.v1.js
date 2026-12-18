// Cost Lines grid on Project: an (i) at the start of each row showing how every calculated column of that row is worked out.
(function () {
	const SPEC = () => (window.SV_FIELDS || {})["Project Cost Line"] || {};
	const esc = (s) => frappe.utils.escape_html(String(s == null ? "" : s));
	const show = (frm, row) => {
		const spec = SPEC();
		const body = Object.keys(spec).map((fn) => {
			const df = frappe.meta.get_docfield("Project Cost Line", fn, frm.doc.name) || { label: fn };
			let t;
			try { t = spec[fn].calc ? spec[fn].calc(row, frm) : ""; } catch (e) { t = "-"; }
			return `<tr><td style="padding:6px 10px;white-space:nowrap;color:#5c636e">${esc(__(df.label))}</td>
				<td style="padding:6px 10px"><code style="background:#f4f5f6;color:#1f2328;padding:1px 5px;border-radius:4px;white-space:normal">${spec[fn].f}</code></td>
				<td style="padding:6px 10px">${t}</td></tr>`;
		}).join("");
		const d = new frappe.ui.Dialog({ title: `${esc(row.cost_head || "Row " + row.idx)}: ${__("how it is calculated")}`, size: "extra-large", fields: [{ fieldtype: "HTML", fieldname: "b" }] });
		d.fields_dict.b.$wrapper.html(`<div style="font-size:12.5px;max-height:65vh;overflow:auto"><table class="table table-bordered">
			<thead><tr><th>${__("Column")}</th><th>${__("Formula")}</th><th>${__("This row")}</th></tr></thead><tbody>${body}</tbody></table>
			${frm.is_dirty() ? `<div style="color:#c73a28">${__("Unsaved changes: save to recalculate these values.")}</div>` : ""}</div>`);
		d.show();
	};
	const paint = (frm) => {
		const grid = frm.fields_dict.custom_cost_lines && frm.fields_dict.custom_cost_lines.grid;
		if (!grid || !grid.wrapper) return;
		grid.wrapper.find(".grid-body .grid-row").each(function () {
			const gr = $(this).data("grid_row");
			const cell = $(this).find(".row-index").first();
			if (!gr || !cell.length || cell.find(".sv-line-info").length) return;
			$(`<span class="sv-line-info" title="${__("How is this calculated")}">&#9432;</span>`)
				.css({ cursor: "pointer", marginRight: "4px", color: "#f7931e", fontSize: "13px", fontWeight: 600 })
				.on("click mousedown", (e) => { e.stopPropagation(); if (e.type === "click") { e.preventDefault(); show(frm, gr.doc); } })
				.prependTo(cell);
		});
	};
	frappe.ui.form.on("Project", {
		refresh(frm) {
			const run = () => paint(frm);
			run(); setTimeout(run, 500);
			const el = frm.fields_dict.custom_cost_lines && frm.fields_dict.custom_cost_lines.grid.wrapper.get(0);
			if (el && !el._svLineObs) {
				el._svLineObs = new MutationObserver(() => { el._svLineObs.disconnect(); run(); el._svLineObs.observe(el, { childList: true, subtree: true }); });
				el._svLineObs.observe(el, { childList: true, subtree: true });
			}
		},
	});
})();
