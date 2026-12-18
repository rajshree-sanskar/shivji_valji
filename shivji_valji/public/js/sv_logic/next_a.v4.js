// Suggest from Past Projects: Quotation and Rental Costing forms, plus the (i) popups for the Cost Benchmark by Area Band report.
// Server side: shivji_valji/cost_suggest.py
(function () {
	const esc = (s) => frappe.utils.escape_html(String(s == null ? "" : s));
	const n = (v, d = 0) => (window.sv_n ? window.sv_n(v, d) : format_number(flt(v), null, d));
	const c = (v, d = 0) => (window.sv_c ? window.sv_c(v, d) : format_currency(flt(v), "INR", d));
	const pc = (v) => n(v, 1) + "%";
	const b = (t) => `<b>${t}</b>`;
	const MIN_PROGRESS = 5;

	const RULE = `Each past project's actual cost is projected to the end of the job (actual / progress, where progress = days elapsed / planned days), so projects at different stages are compared fairly. ` +
		`Projects under ${MIN_PROGRESS}% progress, or with no actual quantity yet, are left out. Only projects in the same shed size band are used; if a band has fewer than 2 projects the nearest band is used and the row says so.`;

	// ---------------------------------------------------------------- shared popup
	const info = (title, f, note, body) => {
		const d = new frappe.ui.Dialog({ title: `${title}: how it is calculated`, size: "large", fields: [{ fieldtype: "HTML", fieldname: "b" }] });
		d.fields_dict.b.$wrapper.html(`<div style="font-size:13px">
			<div style="margin-bottom:8px"><b>Formula:</b> <code style="background:#f4f5f6;color:#1f2328;padding:2px 6px;border-radius:4px;white-space:normal">${f}</code></div>
			${note ? `<div style="margin-bottom:8px;color:#5c636e">${note}</div>` : ""}
			${body ? `<div style="margin-top:6px"><b>Worked example:</b> ${body}</div>` : ""}</div>`);
		d.show();
	};
	const range = (o, fmt) => `${fmt(o.min)} to ${fmt(o.max)}`;

	// ---------------------------------------------------------------- dialog
	// rows: [{ key, head, uom, n, note, cur: {text, amt}, avg: {text, rng}, sug: {text, amt}, diff, ok }]
	// specs: { cur, avg, sug, diff } -> { f, note, calc: (row) => html } ; first row is used for the worked example
	const open_dialog = ({ title, intro, rows, first_col, cur_label, specs, on_use, foot }) => {
		const th = (label, k) => `<th style="padding:6px 8px;white-space:nowrap">${label}<span class="sv-nx-info" data-k="${k}" title="${__("How is this calculated")}" style="cursor:pointer;margin-left:5px;color:#f7931e;font-size:13px;font-weight:600">&#9432;</span></th>`;
		const body = rows.map((r, i) => `<tr style="${r.ok ? "" : "color:#8a8f98"}">
			<td style="padding:6px 8px"><input type="checkbox" class="sv-nx-pick" data-i="${i}" ${r.ok ? "checked" : "disabled"}></td>
			<td style="padding:6px 8px;white-space:nowrap">${esc(r.head)}</td>
			<td style="padding:6px 8px">${r.cur.text}</td>
			<td style="padding:6px 8px">${r.ok ? r.avg.text : esc(r.note || "No past data")}${r.ok ? `<div style="color:#8a8f98;font-size:11.5px">${r.avg.rng}</div>` : ""}</td>
			<td style="padding:6px 8px">${r.ok ? b(r.sug.text) : "-"}</td>
			<td style="padding:6px 8px;white-space:nowrap">${r.ok && r.diff != null ? (r.diff > 0 ? "+" : "") + pc(r.diff) : "-"}</td></tr>
			${r.ok && r.note ? `<tr><td></td><td colspan="5" style="padding:0 8px 6px;color:#8a8f98;font-size:11.5px">${esc(r.note)}</td></tr>` : ""}`).join("");
		const d = new frappe.ui.Dialog({
			title: __(title), size: "extra-large",
			fields: [{ fieldtype: "HTML", fieldname: "t" }],
			primary_action_label: __("Use Selected"),
			primary_action: () => {
				const sel = [];
				d.$wrapper.find(".sv-nx-pick:checked").each((_, el) => sel.push(rows[+el.dataset.i]));
				if (!sel.length) return frappe.msgprint(__("Tick at least one line to use."));
				on_use(sel);
				d.hide();
			},
		});
		d.fields_dict.t.$wrapper.html(`<div style="font-size:13px">
			<p style="color:#5c636e;margin-bottom:10px">${esc(intro)}</p>
			<div style="overflow:auto;max-height:60vh"><table class="table" style="font-size:12.5px;margin:0">
			<thead><tr style="border-bottom:1px solid #d1d8dd;color:#5c636e"><th style="width:28px"></th><th style="padding:6px 8px">${first_col}</th>${th(cur_label, "cur")}${th("Past Projects Average", "avg")}${th("Suggested", "sug")}${th("Difference", "diff")}</tr></thead>
			<tbody>${body}</tbody></table></div>
			${foot ? `<p style="color:#8a8f98;font-size:11.5px;margin-top:8px">${foot}</p>` : ""}</div>`);
		d.$wrapper.find(".sv-nx-info").on("click", (e) => {
			e.preventDefault(); e.stopPropagation();
			const k = e.currentTarget.dataset.k, s = specs[k], r = rows.find((x) => x.ok) || rows[0];
			info(esc({ cur: cur_label, avg: "Past Projects Average", sug: "Suggested", diff: "Difference" }[k]), s.f, s.note, r ? `${esc(r.head)}: ${s.calc(r)}` : "No lines yet.");
		});
		d.show();
	};

	const common_specs = (cur_label, unit_note) => ({
		avg: { f: "Average over the past projects in the same size band of: cost at completion / shed area" + unit_note, note: RULE },
		diff: { f: "(Suggested - Your Estimate) / Your Estimate x 100", note: "Positive means past projects cost more than you estimated. Shown as a dash when there is no estimate to compare with." },
	});

	// ---------------------------------------------------------------- Project
	const project_rows = (res) =>
		res.heads.map((h) => {
			const has = h.suggested, e = h.estimate;
			return {
				key: h.head, head: h.head, uom: h.uom, n: h.n, note: h.note, h,
				ok: !!has,
				cur: { text: h.has_line ? `${n(e.qty, 2)} x ${c(e.rate)}<div style="color:#8a8f98;font-size:11.5px">${c(e.amount)}</div>` : "No line yet", amt: e.amount },
				avg: has ? { text: `${n(h.qty_k.avg * res.area / 1000, 2)} x ${c(h.rate.avg)}`, rng: `${n(h.n)} project${h.n == 1 ? "" : "s"}, cost per sq ft ${c(h.psf.min, 2)} to ${c(h.psf.max, 2)}` } : {},
				sug: has ? { text: `${c(h.suggested.amount)}`, qty: h.suggested.qty, rate: h.suggested.rate, amt: h.suggested.amount } : {},
				diff: has ? h.diff_pct : null,
			};
		});

	const project_specs = (res) => {
		const u = (r) => r.uom;
		return {
			cur: { f: "Estimated Qty x Estimated Rate (from the cost line on this project)", calc: (r) => (r.h.has_line ? `${n(r.h.estimate.qty, 2)} ${esc(u(r))} x ${c(r.h.estimate.rate)} = ${b(c(r.cur.amt))}` : "no cost line for this head yet") },
			avg: { f: "Qty: average of (quantity at completion / (shed area / 1,000)) x this shed's area / 1,000. Rate: average of (actual amount / actual qty)", note: RULE,
				calc: (r) => `${n(r.h.n)} project(s), area ${n(res.area)} sq ft. Qty: ${n(r.h.qty_k.avg, 2)} per 1,000 sq ft x ${n(res.area / 1000, 2)} = ${b(n(r.h.qty_k.avg * res.area / 1000, 2))} ${esc(u(r))} (range ${range(r.h.qty_k, (v) => n(v, 2))} per 1,000 sq ft). Rate: average ${b(c(r.h.rate.avg, 2))} per ${esc(u(r))}, range ${range(r.h.rate, (v) => c(v, 2))}.` },
			sug: { f: "Suggested Qty x Suggested Rate (the past-projects averages above)", note: "Qty and rate are filled into the cost line when you use the suggestion; the amount is then recalculated on save.",
				calc: (r) => `${n(r.sug.qty, 2)} x ${c(r.sug.rate, 2)} = ${b(c(r.sug.amt))}` },
			diff: Object.assign(common_specs().diff, { calc: (r) => (r.diff == null ? "no estimate to compare" : `(${c(r.sug.amt)} - ${c(r.cur.amt)}) / ${c(r.cur.amt)} x 100 = ${b(pc(r.diff))}`) }),
		};
	};

	const use_on_project = (frm, sel) => {
		sel.forEach((r) => {
			let row = (frm.doc.custom_cost_lines || []).find((l) => l.cost_head === r.head);
			if (!row) { row = frm.add_child("custom_cost_lines", { cost_head: r.head, uom: r.uom }); }
			row.est_qty = r.sug.qty; row.est_rate = r.sug.rate; row.est_amount = flt(r.sug.qty) * flt(r.sug.rate);
		});
		frm.refresh_field("custom_cost_lines");
		frm.dirty();
		frappe.show_alert({ message: __("Estimates updated for {0} line(s). Save to keep them.", [sel.length]), indicator: "orange" });
	};

	const project_dialog = (frm) => {
		if (frm.is_new()) return frappe.msgprint(__("Save the project first, then suggestions can be worked out from its shed area."));
		frappe.call({ method: "shivji_valji.cost_suggest.suggest_for_project", args: { project: frm.doc.name }, freeze: true }).then((r) => {
			const res = r.message || {};
			if (!res.ok) return frappe.msgprint(res.message);
			open_dialog({
				title: "Suggest from Past Projects", intro: res.message, rows: project_rows(res), first_col: "Cost Head", cur_label: "Your Estimate",
				specs: project_specs(res), on_use: (sel) => use_on_project(frm, sel),
				foot: res.projects < 5 ? __("Only a few past projects match, so treat these as a guide, not a rule.") : "",
			});
		});
	};


	// ---------------------------------------------------------------- Rental Costing
	const RC_FIELDS = ["mob_demob", "labour", "transport", "consumables", "site_overhead_monthly"];
	const costing_dialog = (frm, o = {}) => {
		const area = o.area != null ? o.area : frm.doc.area_sqft;
		if (!flt(area)) return frappe.msgprint(__("Enter the shed area first."));
		frappe.call({ method: "shivji_valji.cost_suggest.suggest_for_costing", args: { area_sqft: area, product: o.product != null ? o.product : frm.doc.product, months: o.months != null ? o.months : frm.doc.period_months }, freeze: true }).then((r) => {
			const res = r.message || {};
			if (!res.ok) return frappe.msgprint(res.message);
			const rows = RC_FIELDS.map((fn) => {
				const f = res.fields[fn], cur = flt(o.cur ? o.cur(fn) : frm.doc[fn]), ok = f.n >= 1 && f.value > 0;
				return {
					key: fn, head: f.label, n: f.n, note: f.note, f, fn, ok, cur: { text: c(cur), amt: cur },
					avg: ok ? { text: `${c(f.per_sqft.avg, 2)} per sq ft${fn === "site_overhead_monthly" ? " per month" : ""}`, rng: `${n(f.n)} project${f.n == 1 ? "" : "s"}, ${c(f.per_sqft.min, 2)} to ${c(f.per_sqft.max, 2)}` } : {},
					sug: { text: c(f.value), amt: f.value },
					diff: ok && cur ? (f.value - cur) / cur * 100 : null,
				};
			});
			const mo = fn => fn === "site_overhead_monthly";
			open_dialog({
				title: "Suggest from Past Projects", intro: res.message, rows, first_col: "Job Cost", cur_label: "Your Estimate",
				specs: {
					cur: { f: "The amount currently entered in this field of the costing", calc: (r) => b(c(r.cur.amt)) },
					avg: { f: "Average over the past projects in the same size band of: cost at completion / shed area (site overhead: also / project months)", note: RULE,
						calc: (r) => `${n(r.f.n)} project(s): ${b(c(r.f.per_sqft.avg, 2))} per sq ft${mo(r.fn) ? " per month" : ""}, range ${range(r.f.per_sqft, (v) => c(v, 2))}. Past ${esc(r.f.head)} costs are used for this line.` },
					sug: { f: "Average cost per sq ft x shed area (site overhead: per month, the same figure you enter in the costing)", note: "Job costs are one-off for the whole job; site overhead is per month of the contract.",
						calc: (r) => `${c(r.f.per_sqft.avg, 2)} x ${n(res.area)} sq ft = ${b(c(r.sug.amt))}` },
					diff: { f: "(Suggested - Your Estimate) / Your Estimate x 100", note: "Positive means past projects cost more than you estimated. Shown as a dash when the field is empty.",
						calc: (r) => (r.diff == null ? "no estimate to compare" : `(${c(r.sug.amt)} - ${c(r.cur.amt)}) / ${c(r.cur.amt)} x 100 = ${b(pc(r.diff))}`) },
				},
				on_use: o.on_use || ((sel) => {
					sel.forEach((r) => frm.set_value(r.fn, r.sug.amt));
					frm.dirty();
					frappe.show_alert({ message: __("Job costs updated. Save to keep them."), indicator: "orange" });
				}),
				foot: res.projects < 5 ? __("Only a few past projects match, so treat these as a guide, not a rule.") : "",
			});
		});
	};
	frappe.ui.form.on("Rental Costing", {
		refresh(frm) {
			frm.add_custom_button(__("Suggest from Past Projects"), () => costing_dialog(frm), __("Cost Tracking"));
		},
	});

	// ---------------------------------------------------------------- Quotation (where the suggestion is needed: while pricing a new job)
	const quotation_dialog = async (frm) => {
		const rc = frm.doc.custom_rental_costing;
		let area = (frm.doc.items || []).reduce((t, i) => t + flt(i.qty), 0), months = 0, doc = null;
		if (rc) {
			doc = (await frappe.db.get_doc("Rental Costing", rc));
			if (!flt(area) && flt(doc.area_sqft)) area = flt(doc.area_sqft);
			months = flt(doc.period_months);
		}
		if (!flt(area)) return frappe.msgprint(__("Add the shed area (item quantity in sq ft) to the quotation first."));
		costing_dialog(frm, {
			area, months, product: doc ? doc.product : null,
			cur: (fn) => (doc ? flt(doc[fn]) : 0),
			on_use: (sel) => {
				if (!rc) return frappe.msgprint(__("Link a Rental Costing to this quotation to apply the suggested costs."));
				Promise.all(sel.map((r) => frappe.db.set_value("Rental Costing", rc, r.fn, r.sug.amt))).then(() => frappe.show_alert({ message: __("Suggested costs applied to {0}.", [rc]), indicator: "orange" }));
			},
		});
	};

	// ---------------------------------------------------------------- report column popups
	if (window.sv_register_cols) {
		const q = (r) => `${n(r.n)} project(s) in ${esc(r.band)}`;
		const E = (r) => !r.n;
		window.sv_register_cols({
			"Cost Benchmark by Area Band": {
				row: (r) => `${r.band}, ${r.head}`,
				cols: {
					n: { f: "Number of past projects in the band with usable actuals for the head", calc: (r) => `${q(r)}: ${esc(r.projects || "none")}` },
					qty_k: { f: "Average of (actual qty / progress) / (shed area / 1,000) over the projects. " + RULE, calc: (r) => (E(r) ? "no projects yet" : `${q(r)}: average ${n(r.qty_k, 2)} ${esc(r.uom)} per 1,000 sq ft`) },
					rate: { f: "Average of (actual amount / actual qty) over the projects", calc: (r) => (E(r) ? "no projects yet" : `${q(r)}: average ${c(r.rate, 2)} per ${esc(r.uom)}`) },
					rate_min: { f: "Smallest (actual amount / actual qty) among the projects", calc: (r) => (E(r) ? "no projects yet" : `lowest of ${q(r)} = ${c(r.rate_min, 2)}`) },
					rate_max: { f: "Largest (actual amount / actual qty) among the projects", calc: (r) => (E(r) ? "no projects yet" : `highest of ${q(r)} = ${c(r.rate_max, 2)}`) },
					psf: { f: "Average of (actual amount / progress) / shed area over the projects", note: "The chart adds up this figure across the cost heads for each band.", calc: (r) => (E(r) ? "no projects yet" : `${q(r)}: average ${c(r.psf, 2)} per sq ft`) },
					psf_min: { f: "Smallest (actual amount / progress) / shed area among the projects", calc: (r) => (E(r) ? "no projects yet" : `lowest of ${q(r)} = ${c(r.psf_min, 2)} per sq ft`) },
					psf_max: { f: "Largest (actual amount / progress) / shed area among the projects", calc: (r) => (E(r) ? "no projects yet" : `highest of ${q(r)} = ${c(r.psf_max, 2)} per sq ft`) },
				},
			},
		});
	}
})();
