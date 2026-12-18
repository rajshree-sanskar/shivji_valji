// Field-level "how is this calculated" specs for every value this app's own code computes.
// Each spec mirrors the Python that stores the value (doctype controllers, hooks.py doc_events, daily jobs)
// and works the numbers with the document's own fields. Drawn by the framework in shivji.v7.js.
(function () {
	if (!window.sv_register_fields) return;
	const n = sv_n, c = sv_c, pc = sv_pc;
	const D = sv_d;
	const e = (s) => frappe.utils.escape_html(String(s == null ? "" : s));
	const b = (s) => `<b>${s}</b>`;
	const day = (v) => (v ? String(v).slice(0, 10) : "");
	const today = () => frappe.datetime.now_date();
	const saved = (d) => day(d.modified) || today(); // the date the stored value was last recalculated
	const diff = (a, z) => frappe.datetime.get_diff(a, z); // days a - z
	const mark = (t, hit) => (hit ? `<b>${t} &#10004;</b>` : `<span style="color:#8a8f98">${t}</span>`);
	const rules = (list) => list.map(([t, hit], i) => [`Rule ${i + 1}`, mark(t, hit)]);
	const sum = (rows, f) => (rows || []).reduce((s, r) => s + flt(r[f]), 0);
	const hours = (a, z) => (new Date(String(a).replace(" ", "T")) - new Date(String(z).replace(" ", "T"))) / 36e5;

	// ------------------------------------------------------------------ Rental Costing (rental_costing.py)
	const rc_parts = (doc) => {
		const cost = flt(doc.purchase_cost_psf), life = flt(doc.life_months) || 1;
		const area = flt(doc.area_sqft) || 1, months = flt(doc.period_months) || 1;
		const util = flt(doc.utilisation_pct) || 100;
		const dep = cost / life;
		const refurb = (cost * flt(doc.refurb_pct)) / 100 / life;
		const loss = (cost * flt(doc.loss_pct)) / 100 / life;
		const money = (cost * flt(doc.cost_of_money_pct)) / 100 / 12;
		const one_time = flt(doc.mob_demob) + flt(doc.labour) + flt(doc.transport) + flt(doc.consumables);
		const rate = flt(doc.quoted_rate_psf_pm) || flt(doc.target_price_psf_pm);
		const total = rate * area * months, adv = (total * flt(doc.advance_pct)) / 100;
		return { cost, life, area, months, util, dep, refurb, loss, money, one_time, rate, total, adv, rest: (total - adv) / months,
			mr: flt(doc.cost_of_money_pct) / 100 / 12, pd: flt(doc.payment_days),
			spread: one_time / (area * months), overhead: flt(doc.site_overhead_monthly) / area };
	};
	const CASH_NOTE = "Contract value here = Quoted Rate (or the Target Price when no rate is quoted) x Area x Months. The schedule is rebuilt on every save, dated from the save date.";

	sv_register_fields({
		"Rental Costing": {
			material_cost_psf_pm: {
				f: "(Depreciation + Refurbishment + Loss + Cost of Money) / Utilisation %; Depreciation = Purchase Cost / Life; Refurbishment = Purchase Cost x Refurb % / Life; Loss = Purchase Cost x Loss % / Life; Cost of Money = Purchase Cost x Cost of Money % / 12",
				note: "Idle time of the fleet is charged to the jobs that do go out, so the cost is divided by utilisation (100% when blank).",
				calc: (d) => {
					const p = rc_parts(d), sub = p.dep + p.refurb + p.loss + p.money;
					return [
						["Depreciation", `Purchase cost / Life = ${c(p.cost, 2)} / ${n(p.life)} = ${c(p.dep, 4)}`],
						["Refurbishment", `${c(p.cost, 2)} x ${pc(d.refurb_pct, 2)} / ${n(p.life)} = ${c(p.refurb, 4)}`],
						["Loss", `${c(p.cost, 2)} x ${pc(d.loss_pct, 2)} / ${n(p.life)} = ${c(p.loss, 4)}`],
						["Cost of money", `${c(p.cost, 2)} x ${pc(d.cost_of_money_pct, 2)} / 12 = ${c(p.money, 4)}`],
						["Sub-total", `${c(p.dep, 4)} + ${c(p.refurb, 4)} + ${c(p.loss, 4)} + ${c(p.money, 4)} = ${c(sub, 4)}`],
						["Material cost", `${c(sub, 4)} / ${pc(p.util, 2)} = ${b(c(d.material_cost_psf_pm, 2))} per sq ft per month`],
					];
				},
			},
			full_cost_psf_pm: {
				f: "Material Cost + One-time Costs / (Area x Months) + Site Overheads per month / Area",
				calc: (d) => {
					const p = rc_parts(d);
					return [
						["One-time costs", `Mob/Demob + Labour + Transport + Consumables = ${c(d.mob_demob)} + ${c(d.labour)} + ${c(d.transport)} + ${c(d.consumables)} = ${c(p.one_time)}`],
						["Spread per sq ft/month", `${c(p.one_time)} / (${n(p.area)} sq ft x ${n(p.months)} months) = ${c(p.spread, 4)}`],
						["Site overhead", `${c(d.site_overhead_monthly)} / ${n(p.area)} sq ft = ${c(p.overhead, 4)}`],
						["Full cost", `${c(d.material_cost_psf_pm, 4)} + ${c(p.spread, 4)} + ${c(p.overhead, 4)} = ${b(c(d.full_cost_psf_pm, 2))} per sq ft per month`],
					];
				},
			},
			floor_price_psf_pm: {
				f: "Full Cost x (1 + Floor Margin %)",
				calc: (d) => [["Floor price", `${c(d.full_cost_psf_pm, 4)} x (1 + ${pc(d.floor_margin_pct, 2)}) = ${b(c(d.floor_price_psf_pm, 2))} per sq ft per month`]],
			},
			target_price_psf_pm: {
				f: "Full Cost x (1 + Target Margin %)",
				calc: (d) => [["Target price", `${c(d.full_cost_psf_pm, 4)} x (1 + ${pc(d.target_margin_pct, 2)}) = ${b(c(d.target_price_psf_pm, 2))} per sq ft per month`]],
			},
			contract_value_target: {
				f: "Target Price x Area x Contract Period (months)",
				calc: (d) => {
					const p = rc_parts(d);
					return [["Contract value", `${c(d.target_price_psf_pm, 4)} x ${n(p.area)} sq ft x ${n(p.months)} months = ${b(c(d.contract_value_target))}`]];
				},
			},
			contract_value_per_sqft: {
				f: "Target Price x Contract Period (months)",
				calc: (d) => [["Value per sq ft", `${c(d.target_price_psf_pm, 4)} x ${n(rc_parts(d).months)} months = ${b(c(d.contract_value_per_sqft, 2))} per sq ft for the period`]],
			},
			pricing_status: {
				f: "No quoted rate: blank. Quoted ≥ Target: At / Above Target. Floor ≤ Quoted < Target: Below Target - Manager Approval. Quoted < Floor: Below Floor - Director Approval",
				note: "A reason for deviation is mandatory whenever the status starts with 'Below'.",
				calc: (d) => {
					const q = flt(d.quoted_rate_psf_pm), t = flt(d.target_price_psf_pm), f = flt(d.floor_price_psf_pm);
					return [["Quoted rate", q ? c(q, 2) : "not entered"], ["Floor / Target", `${c(f, 2)} / ${c(t, 2)}`]].concat(rules([
						["No quoted rate → blank", !q],
						[`Quoted ≥ Target (${c(q, 2)} ≥ ${c(t, 2)}) → At / Above Target`, q && q >= t],
						[`Floor ≤ Quoted < Target → Below Target - Manager Approval`, q && q < t && q >= f],
						[`Quoted < Floor (${c(q, 2)} < ${c(f, 2)}) → Below Floor - Director Approval`, q && q < f],
					]), [["Result", b(e(d.pricing_status || "(blank)"))]]);
				},
			},
			npv_contract_value: {
				f: "Σ Receipt / (1 + Cost of Money % / 12) ^ (Month + Payment Days / 30); the advance (month 0) is not discounted",
				note: "Shows what the contract is worth today once the wait for each payment is priced at the cost of money. " + CASH_NOTE,
				calc: (d) => {
					const p = rc_parts(d);
					const rows = (d.cash_schedule || []).map((r) => {
						const x = r.month_no ? r.month_no + p.pd / 30 : 0;
						return [`Month ${r.month_no}`, `${c(r.amount)} / (1 + ${n(p.mr * 100, 4)}%) ^ ${n(x, 2)} = ${c(r.discounted)}`];
					});
					return rows.concat([["Present value", `Σ discounted receipts = ${b(c(d.npv_contract_value))} (vs ${c(sum(d.cash_schedule, "amount"))} undiscounted)`]]);
				},
			},
			benchmark_note: {
				f: "Average Actual Cost per sq ft per month of up to 20 Costing Benchmark records for the same Product (one per closed shed), compared with this model's Full Cost",
				calc: (d) => [["Benchmark", e(d.benchmark_note) || "No Costing Benchmark for this product yet"], ["Model full cost", c(d.full_cost_psf_pm, 2)]],
			},
		},
		"Rental Cash Schedule": {
			receipt_date: {
				f: "Month 0 (advance): save date. Month m: save date + m months + Payment Days",
				note: CASH_NOTE,
				row: (r) => `Month ${r.month_no}`,
				calc: (r, frm) => (r.month_no ? `${D(saved(frm.doc))} + ${r.month_no} month(s) + ${n(frm.doc.payment_days)} days = ${b(D(r.receipt_date))}` : `advance on the save date = ${b(D(r.receipt_date))}`),
			},
			amount: {
				f: "Advance (month 0) = Contract Value x Advance %; each month = (Contract Value - Advance) / Months",
				note: CASH_NOTE,
				row: (r) => `Month ${r.month_no}`,
				calc: (r, frm) => {
					const p = rc_parts(frm.doc);
					const cv = `contract value ${c(p.rate, 2)} x ${n(p.area)} sq ft x ${n(p.months)} months = ${c(p.total)}`;
					return r.month_no
						? `(${c(p.total)} - advance ${c(p.adv)}) / ${n(p.months)} months = ${b(c(r.amount))} (${cv})`
						: `${c(p.total)} x ${pc(frm.doc.advance_pct)} = ${b(c(r.amount))} (${cv})`;
				},
			},
			cumulative: {
				f: "Running total: previous row's Cumulative + this row's Receipt",
				row: (r) => `Month ${r.month_no}`,
				calc: (r, frm) => {
					const prev = (frm.doc.cash_schedule || []).filter((x) => x.idx < r.idx).pop();
					return `${c(prev ? prev.cumulative : 0)} + ${c(r.amount)} = ${b(c(r.cumulative))}`;
				},
			},
			discounted: {
				f: "Receipt / (1 + Cost of Money % / 12) ^ (Month + Payment Days / 30); month 0 (advance) is not discounted",
				row: (r) => `Month ${r.month_no}`,
				calc: (r, frm) => {
					const p = rc_parts(frm.doc);
					if (!r.month_no) return `advance, not discounted = ${b(c(r.discounted))}`;
					const x = r.month_no + p.pd / 30;
					return `${c(r.amount)} / (1 + ${n(p.mr * 100, 4)}%) ^ (${r.month_no} + ${n(p.pd)}/30 = ${n(x, 2)}) = ${b(c(r.discounted))}`;
				},
			},
		},
	});

	// ------------------------------------------------------------------ Shed (shed.py, sales.shed_validate, finance.shed_refresh_financials, hr.post_daily_labour)
	const shed_rev = (d) => {
		const months = Math.max(diff(saved(d), d.start_date) / 30, 0);
		return { months, rev: flt(d.revenue_to_date) || flt(d.monthly_revenue) * months };
	};
	sv_register_fields({
		Shed: {
			days_to_end: {
				f: "Contract End Date − today",
				note: "Recalculated on every save and by the daily job that re-saves every shed that is not Closed.",
				calc: (d) => [["Last recalculated", D(saved(d))], ["Days to end", `${D(d.end_date)} − ${D(saved(d))} = ${n(diff(d.end_date, saved(d)))} days`], ["Stored", b(n(d.days_to_end))]],
			},
			monthly_revenue: {
				f: "Area (sq ft) x Monthly Rate per sq ft",
				calc: (d) => [["Monthly revenue", `${n(d.area_sqft)} sq ft x ${c(d.monthly_rate_psf, 2)} = ${b(c(d.monthly_revenue))}`]],
			},
			cost_to_date: {
				f: "Σ (Debit − Credit) of GL Entries on the shed's Cost Centre whose account root type is Expense. When that is zero the previous value is kept; if there is none, Σ (Labour Cost + Material Cost) of the Repairs table",
				note: "Recalculated on every save and by the daily shed refresh.",
				calc: (d) => {
					const rep = (d.repairs || []).reduce((s, r) => s + flt(r.labour_cost) + flt(r.material_cost), 0);
					return [
						["Cost centre", e(d.cost_center || "-")],
						["Repairs table", `${(d.repairs || []).length} repair(s): Σ labour + material = ${c(rep)}`],
						["Source", flt(d.cost_to_date) && Math.abs(flt(d.cost_to_date) - rep) < 0.5 ? "equals the repair total (no ledger cost on the cost centre yet)" : "ledger: Expense accounts on the shed's cost centre"],
						["Cost to date", b(c(d.cost_to_date))],
					];
				},
			},
			revenue_to_date: {
				f: "Σ Net Total (company currency) of submitted Sales Invoices with Shed = this shed; if none, −Σ (Debit − Credit) on Income accounts of the shed's Cost Centre; if both are zero the previous value is kept",
				calc: (d) => [["Cost centre", e(d.cost_center || "-")], ["Revenue to date", b(c(d.revenue_to_date))]],
			},
			margin_pct: {
				f: "(Revenue − Cost to Date) / Revenue x 100, where Revenue = Revenue to Date, or Monthly Revenue x months since start (days / 30) when no revenue is recorded",
				calc: (d) => {
					const r = shed_rev(d);
					return [
						["Revenue", flt(d.revenue_to_date) ? `Revenue to date = ${c(r.rev)}` : `${c(d.monthly_revenue)} x ${n(r.months, 2)} months (${D(d.start_date)} to ${D(saved(d))}) = ${c(r.rev)}`],
						["Margin", r.rev ? `(${c(r.rev)} − ${c(d.cost_to_date)}) / ${c(r.rev)} x 100 = ${b(pc(d.margin_pct))}` : `no revenue → ${b(pc(0))}`],
					];
				},
			},
			effort_days: {
				f: "Running total: + number of crew rows ticked Present on each submitted Site Daily Report of this shed",
				note: "Added when the report's daily labour cost (attendance x employee daily rate) is posted to the ledger; reports whose crew has no daily rate add nothing.",
				calc: (d) => [["Effort days", b(n(d.effort_days, 1))]],
			},
		},
	});

	// ------------------------------------------------------------------ small own DocTypes
	const proj_p = (d) => {
		const s = d.expected_start_date, en = d.expected_end_date;
		if (!s || !en) return { p: 0, txt: "no expected start / end date → 0" };
		const ref = saved(d) < en ? saved(d) : en, tot = Math.max(diff(en, s), 1), el = diff(ref, s);
		const p = Math.max(0, Math.min(1, el / tot));
		return { p, txt: `days from ${D(s)} to ${D(ref)} / days from ${D(s)} to ${D(en)} = ${n(el)} / ${n(tot)} = ${n(p * 100, 2)}%` };
	};

	sv_register_fields({
		"Warehouse Work Log": {
			turnaround_days: {
				f: "Ready for Dispatch On − Returned On (days)",
				calc: (d) => (d.returned_on && d.ready_for_dispatch_on ? [["Turnaround", `${D(d.ready_for_dispatch_on)} − ${D(d.returned_on)} = ${b(n(d.turnaround_days))} days`]] : [["Turnaround", "Needs both dates"]]),
			},
		},
		"Month Close": {
			percent_done: {
				f: "Tasks with status Done / all tasks x 100",
				calc: (d) => {
					const t = (d.tasks || []).length, done = (d.tasks || []).filter((x) => x.status === "Done").length;
					return [["Percent done", t ? `${n(done)} / ${n(t)} x 100 = ${b(pc(d.percent_done))}` : "No tasks → 0%"]];
				},
			},
		},
		"Site Issue": {
			target_date: {
				f: "Only when left blank: save date + 2 days for Critical, + 7 days for any other severity. A date you type is kept.",
				calc: (d) => {
					const add = d.severity === "Critical" ? 2 : 7, base = day(d.creation);
					const exp = base ? frappe.datetime.add_days(base, add) : "";
					return [["Severity", `${e(d.severity || "-")} → + ${add} days`], ["Default", base ? `${D(base)} (created) + ${add} = ${D(exp)}` : "-"],
						["Target date", `${b(D(d.target_date))}${exp && day(d.target_date) !== exp ? " (entered by hand or set on a later save)" : ""}`]];
				},
			},
		},
		"Transport Trip": (() => {
			const s = {
				f: "Copied from the quote row ticked Selected (only one may be ticked). When none is ticked the lowest quote is only suggested and the previous selection is kept.",
				calc: (d) => (d.quotes || []).map((q) => [e(q.transporter), `${c(q.rate)}${q.selected ? " ← " + b("selected") : ""}`]).concat([["Result", `${e(d.selected_transporter || "-")} at ${b(c(d.selected_rate))}`]]),
			};
			return { selected_transporter: s, selected_rate: s };
		})(),
		"Worker Output Entry": {
			amount: {
				f: "Output Qty x Rate per Unit",
				note: "On submit this amount is paid through an Additional Salary (component 'Output Pay').",
				calc: (d) => [["Amount", `${n(d.output_qty, 2)} x ${c(d.rate_per_unit, 2)} = ${b(c(d.amount, 2))}`]],
			},
		},
		"Gate Pass": {
			required_docs: {
				f: "Document Type of every Client Compliance Requirement of this customer, comma-separated",
				calc: (d) => [["Customer", e(d.customer)], ["Required documents", b(e(d.required_docs) || "none on record")]],
			},
		},
		"Gate Pass Worker": {
			file_status: {
				f: "Complete when the worker file has no gaps, else 'Missing: …'. Gaps: ID Number, Bank name + account no, UAN (PF), ESIC No, Photo; Medical / Insurance / Training expiry blank or before today",
				note: "Checked live from the Employee record on every save; a gate pass with gaps cannot be Ready / Submitted / Issued.",
				row: (r) => e(r.employee_name || r.employee),
				calc: (r) => b(e(r.file_status || "-")),
			},
		},
		"Target Cluster": {
			distance_from_yard_km: {
				f: "Great-circle (haversine) distance from the yard (Shivji Valji Settings › Yard Lat / Yard Lng) to this cluster's latitude / longitude, Earth radius 6,371 km, rounded to whole km",
				calc: (d) => [["Cluster", `${n(d.latitude, 4)}, ${n(d.longitude, 4)}`], ["Distance", `${b(n(d.distance_from_yard_km))} km`]],
			},
		},
		"Shed Closure Review": (() => {
			const mon = {
				f: "max((Shed End Date − Shed Start Date) / 30, 1)",
				calc: (d) => [["Months live", `${b(n(d.months_live, 2))} (days between the shed's start and end dates / 30, at least 1)`]],
			};
			return {
				months_live: mon,
				budget_cost: { f: "Σ Budget Amount of Budgets (not cancelled) on the shed's Cost Centre", calc: (d) => [["Budget", b(c(d.budget_cost))]] },
				actual_cost: { f: "Σ (Debit − Credit) of GL Entries on the shed's Cost Centre, Expense accounts", calc: (d) => [["Actual cost", b(c(d.actual_cost))]] },
				actual_revenue: {
					f: "Σ Net Total (company currency) of submitted Sales Invoices for the shed; if none, −Σ (Debit − Credit) on Income accounts of the shed's Cost Centre",
					calc: (d) => [["Actual revenue", b(c(d.actual_revenue))]],
				},
				variance: { f: "Actual Cost − Budget Cost", calc: (d) => [["Variance", `${c(d.actual_cost)} − ${c(d.budget_cost)} = ${b(c(d.variance))}`]] },
				actual_cost_psf_pm: {
					f: "Actual Cost / max(Area x Months Live, 1)",
					note: "On submit this figure and the margin are fed back into Costing Benchmark for the product.",
					calc: (d) => [["Cost per sq ft per month", `${c(d.actual_cost)} / (${n(d.area_sqft)} sq ft x ${n(d.months_live, 2)} months) = ${c(flt(d.actual_cost) / Math.max(flt(d.area_sqft) * flt(d.months_live), 1), 4)} → stored ${b(c(d.actual_cost_psf_pm, 2))}`]],
				},
				margin_pct: {
					f: "(Actual Revenue − Actual Cost) / Actual Revenue x 100; 0 when there is no revenue",
					calc: (d) => [["Margin", flt(d.actual_revenue) ? `(${c(d.actual_revenue)} − ${c(d.actual_cost)}) / ${c(d.actual_revenue)} x 100 = ${b(pc(d.margin_pct))}` : `no revenue → ${b(pc(0))}`]],
				},
			};
		})(),
		"Site Checklist": {
			issues_raised: {
				f: "On submit: number of check points with result 'Not OK' (each one raises a Site Issue, Critical if the point is critical, else Minor)",
				calc: (d) => {
					const bad = (d.results || []).filter((r) => r.result === "Not OK");
					return [["Not OK", bad.map((r) => e(r.check)).join(", ") || "none"], ["Issues raised", `${b(n(d.issues_raised))}${d.docstatus ? "" : " (counted on submit)"}`]];
				},
			},
		},
		"Reverse Auction": (() => {
			const avg = (d) => {
				const m = /in (\d+) past auctions: (-?[\d.]+)%/.exec(d.brief_notes || "");
				return m ? { k: +m[1], a: flt(m[2]) / 100 } : null;
			};
			const AVG = "Average L1 discount = mean of (1 − Final L1 Price / Target Price) over all other Completed auctions with both prices; 8% when there are none";
			return {
				floor_price: { f: "Floor Price per sq ft per month of the linked Rental Costing", calc: (d) => [["Floor", `${e(d.rental_costing || "-")}: ${b(c(d.floor_price, 2))}`]] },
				target_price: { f: "Target Price per sq ft per month of the linked Rental Costing", calc: (d) => [["Target", `${e(d.rental_costing || "-")}: ${b(c(d.target_price, 2))}`]] },
				brief_notes: { f: AVG, calc: (d) => [["Brief", e(d.brief_notes) || "Needs a target price"]] },
				suggested_opening_bid: {
					f: "max(Floor Price, Target Price x (1 − max(Average L1 discount, 0) / 2))",
					note: AVG,
					calc: (d) => {
						const a = avg(d);
						if (!a) return [["Opening bid", "Needs a target price"]];
						const v = flt(d.target_price) * (1 - Math.max(a.a, 0) / 2);
						return [["Average L1 discount", `${n(a.k)} past auctions: ${pc(a.a * 100)}`], ["Target less half the discount", `${c(d.target_price, 2)} x (1 − ${pc(Math.max(a.a, 0) * 100)} / 2) = ${c(v, 2)}`],
							["Opening bid", `max(floor ${c(d.floor_price, 2)}, ${c(v, 2)}) = ${b(c(d.suggested_opening_bid, 2))}`]];
					},
				},
				bid_decision: {
					f: "Set only while blank: Bid if Floor Price ≤ Target Price x (1 − Average L1 discount) x 1.02, else No Bid",
					note: AVG + ". The discount shown is the one in the current brief; the decision keeps the value it got when first set.",
					calc: (d) => {
						const a = avg(d);
						if (!a) return [["Decision", e(d.bid_decision || "-")]];
						const lim = flt(d.target_price) * (1 - a.a) * 1.02;
						return [["Expected L1 + 2%", `${c(d.target_price, 2)} x (1 − ${pc(a.a * 100)}) x 1.02 = ${c(lim, 2)}`]].concat(rules([
							[`Floor ${c(d.floor_price, 2)} ≤ ${c(lim, 2)} → Bid`, flt(d.floor_price) <= lim],
							[`Floor ${c(d.floor_price, 2)} > ${c(lim, 2)} → No Bid`, flt(d.floor_price) > lim],
						]), [["Stored", b(e(d.bid_decision || "-"))]]);
					},
				},
			};
		})(),
		"Material Reconciliation": {
			total_variance_value: {
				f: "Σ Variance Value of all lines (Variance Qty = Issued − Returned − Consumed; Variance Value = Variance Qty x Rate)",
				note: "Positive and negative lines net off. A sign-off note is mandatory on submit when the total is not zero.",
				calc: (d) => (d.lines || []).map((l) => [e(l.item || `Row ${l.idx}`), `${n(l.variance_qty, 2)} x ${c(l.rate, 2)} = ${c(l.variance_value, 2)}`]).concat([["Total", b(c(d.total_variance_value, 2))]]),
			},
		},
		"Material Reconciliation Line": {
			variance_qty: {
				f: "Issued Qty − Returned Qty − Consumed Qty",
				row: (r) => e(r.item || `Row ${r.idx}`),
				calc: (r) => `${n(r.issued_qty, 2)} − ${n(r.returned_qty, 2)} − ${n(r.consumed_qty, 2)} = ${b(n(r.variance_qty, 2))}`,
			},
			variance_value: {
				f: "Variance Qty x Rate",
				row: (r) => e(r.item || `Row ${r.idx}`),
				calc: (r) => `${n(r.variance_qty, 2)} x ${c(r.rate, 2)} = ${b(c(r.variance_value, 2))}`,
			},
		},
		"Site Cost Allocation Line": {
			share_pct: {
				f: "Basis Area: this shed's Area / Σ Area of all lines x 100. Basis Equal (any other basis): 1 / number of lines x 100",
				note: "When the table is empty on save it is filled with the plant's Live / Extension / Mobilising sheds.",
				row: (r) => e(r.shed || `Row ${r.idx}`),
				calc: (r, frm) => {
					const L = frm.doc.lines || [];
					return frm.doc.basis === "Area" ? `${n(r.area_sqft)} / ${n(sum(L, "area_sqft"))} sq ft x 100 = ${b(pc(r.share_pct, 2))}` : `1 / ${L.length} lines x 100 = ${b(pc(r.share_pct, 2))}`;
				},
			},
			amount: {
				f: "Allocation Amount x Share %",
				note: "On submit a Journal Entry debits each line's amount to that shed's cost centre.",
				row: (r) => e(r.shed || `Row ${r.idx}`),
				calc: (r, frm) => `${c(frm.doc.amount)} x ${pc(r.share_pct, 2)} = ${b(c(r.amount, 2))}`,
			},
		},
		"Payment Run": {
			total: {
				f: "Σ Amount of all lines",
				note: "The total is added up before blank line amounts are filled from the invoice outstanding, so a line filled on this save is counted from the next save.",
				calc: (d) => [["Lines", (d.lines || []).map((l) => c(l.amount)).join(" + ") || "none"], ["Total", b(c(d.total))]],
			},
		},
		"Payment Run Line": {
			amount: {
				f: "When left blank: Outstanding Amount of the Purchase Invoice",
				row: (r) => e(r.purchase_invoice || `Row ${r.idx}`),
				calc: (r) => b(c(r.amount)),
			},
		},
		"Site Daily Report": {
			percent_complete: {
				f: "min(100, Cumulative Area / Shed Area x 100)",
				calc: (d) => {
					const area = flt(d.percent_complete) ? (flt(d.cumulative_area) / flt(d.percent_complete)) * 100 : 0;
					return [["Shed", e(d.shed)], ["Percent complete", `${n(d.cumulative_area)} sq ft${area ? ` / ${n(area)} sq ft (shed area)` : ""} x 100 = ${b(pc(d.percent_complete))}`]];
				},
			},
			headcount: {
				f: "Number of crew rows ticked Present; when no row is ticked, the headcount typed in is kept",
				calc: (d) => [["Present", `${(d.crew || []).filter((r) => r.present).length} of ${(d.crew || []).length} crew rows`], ["Headcount", b(n(d.headcount))]],
			},
			system_headcount: {
				f: "Number of crew rows whose submitted Attendance for the report date is 'Present'",
				calc: (d) => [["Crew", (d.crew || []).map((r) => `${e(r.employee_name || r.employee)}: ${e(r.system_attendance || "-")}`).join("<br>") || "no crew rows"], ["System headcount", b(n(d.system_headcount))]],
			},
			headcount_variance: {
				f: "Crew rows ticked Present − System Headcount (attendance app)",
				calc: (d) => [["Variance", `${n((d.crew || []).filter((r) => r.present).length)} − ${n(d.system_headcount)} = ${b(n(d.headcount_variance))}`]],
			},
		},
		"Site Crew Row": {
			system_attendance: {
				f: "Status of the employee's submitted Attendance on the report date, else 'No record'",
				row: (r) => e(r.employee_name || r.employee),
				calc: (r) => `${r.present ? "present on site" : "not ticked"} · attendance: ${b(e(r.system_attendance || "-"))}`,
			},
		},
		"Handover Pack": {
			area_sqft: {
				f: "Qty of the Sales Order's first item / max(1, whole months in the contract), whole months = (Contract End − Contract Start) days ÷ 30 rounded down",
				note: "Assumes the first order line is billed in sq ft x months.",
				calc: (d) => {
					if (!d.start_date || !d.end_date) return [["Area", "Needs contract start and end on the Sales Order"]];
					const days = diff(d.end_date, d.start_date), m = Math.max(1, Math.floor(days / 30));
					return [["Whole months", `${n(days)} days ÷ 30 → ${n(m)}`], ["Area", `first item qty ${n(flt(d.area_sqft) * m)} / ${n(m)} = ${b(n(d.area_sqft))} sq ft`]];
				},
			},
			payment_milestones: {
				f: "One line per Sales Order billing milestone: Milestone: Percent% - Amount (Due Date or 'on event')",
				calc: (d) => [["Sales Order", e(d.sales_order)]],
			},
		},
		"Shed Extension": {
			suggested_rate: {
				f: "Highest Monthly Rate of the 3 sheds with the same Plant and Product that end last (this shed included) x (1 + Settings › Extension Escalation %), rounded to 2 decimals",
				calc: (d) => [["This shed's rate", c(d.current_rate, 2)], ["Suggested", `${b(c(d.suggested_rate, 2))}${flt(d.current_rate) ? ` (${pc((flt(d.suggested_rate) / flt(d.current_rate) - 1) * 100, 2)} above this shed's rate)` : ""}`]],
			},
		},
		"Preventive Maintenance Task": {
			status: {
				f: "Daily job: an Open / In Progress / Overdue task whose Due Date is before today becomes Overdue. Completed is set by the user (needs photo evidence and every checklist item done).",
				calc: (d) => {
					const late = d.due_date ? diff(today(), d.due_date) : 0;
					return rules([[`Due ${D(d.due_date)} is before today (${n(late)} days late) → Overdue`, d.status === "Overdue"], ["Completed by the user", d.status === "Completed"]]).concat([["Status", b(e(d.status))]]);
				},
			},
			escalated_to: {
				f: "Daily job: set to Administrator (with a to-do) once an overdue task is late by ≥ Settings › PM Overdue Escalation Days",
				calc: (d) => [["Days late", d.due_date ? n(diff(today(), d.due_date)) : "-"], ["Escalated to", b(e(d.escalated_to || "not escalated"))]],
			},
		},
		"Promise to Pay": (() => {
			const s = {
				f: "Daily job, for Open promises whose Promised Date is more than Settings › Promise Grace Days ago: invoice outstanding ≤ 0 → Kept; else → Broken, Escalated ticked and the collection escalation role gets a to-do",
				calc: (d) => [["Promised date", `${D(d.promised_date)} (${n(diff(today(), d.promised_date))} days ago)`], ["Invoice", e(d.sales_invoice)]].concat(rules([
					["Outstanding ≤ 0 → Kept", d.status === "Kept"],
					["Outstanding > 0 → Broken + escalated", d.status === "Broken"],
				]), [["Status", `${b(e(d.status))}${d.escalated ? " · escalated" : ""}`]]),
			};
			return { status: s, escalated: s };
		})(),
		"Compliance Calendar Item": {
			due_date: {
				f: "Created by the daily job each month: day = min(requirement's Due Day, 28) of the month the item is created in",
				calc: (d) => [["Requirement", e(d.requirement)], ["Period", e(d.period)], ["Due date", b(D(d.due_date))]],
			},
		},
		"Costing Benchmark": (() => {
			const s = {
				f: "Written when a Shed Closure Review is submitted: Actual Cost per sq ft per month = Actual Cost / max(Area x Months Live, 1); Margin % = (Revenue − Cost) / Revenue x 100",
				calc: (d) => [["Source shed", e(d.source_shed || "-")], ["Values", `${c(d.actual_cost_psf_pm, 2)} per sq ft per month · margin ${pc(d.margin_pct)}`]],
			};
			return { actual_cost_psf_pm: s, margin_pct: s };
		})(),
		"Billing Flag": {
			estimated_amount: {
				f: "Billable Repair flags (raised from the shed's Repairs table): Labour Cost + Material Cost of the repair. Other flags: as entered.",
				calc: (d) => [["Flag", `${e(d.flag_type)}${d.source_doctype ? ` from ${e(d.source_doctype)} ${e(d.source_name)}` : ""}`], ["Estimated amount", b(c(d.estimated_amount))]],
			},
		},
	});
	sv_register_parents(["Rental Costing", "Gate Pass", "Material Reconciliation", "Site Cost Allocation", "Payment Run", "Site Daily Report"]);

	// ------------------------------------------------------------------ CRM / selling (sales.py)
	const HEALTH = [
		[/(\d+) overdue invoice\(s\), oldest (-?\d+)d/, (m) => (+m[2] > 30 ? 2 : 1), "overdue invoices: +2 if the oldest is > 30 days overdue, else +1"],
		[/(\d+) repairs logged/, () => 1, "3 or more repairs on live sheds: +1"],
		[/(\d+) contract\(s\) ending in 30d/, () => 1, "live sheds ending within 30 days: +1"],
		[/(\d+) broken payment promise/, () => 1, "broken payment promises: +1"],
	];
	const health = (d) => {
		const txt = d.custom_health_reason || "";
		const parts = HEALTH.map(([re, pts, lbl]) => {
			const m = re.exec(txt);
			return { lbl, m, pts: m ? pts(m) : 0 };
		});
		return { parts, score: parts.reduce((s, p) => s + p.pts, 0) };
	};
	const HEALTH_F = "Daily job. Score: overdue invoices +2 if the oldest is > 30 days past due else +1; ≥ 3 repairs on Live/Extension sheds +1; Live/Extension sheds with Days to End ≤ 30 +1; broken Promises to Pay +1. Score ≥ 3 → Red, 1-2 → Amber, 0 → Green";

	const lead_parts = (d) => {
		const v = flt(d.custom_est_value);
		const val = v >= 5000000 ? 40 : v >= 2000000 ? 30 : v >= 500000 ? 20 : v ? 10 : 0;
		const urg = { High: 20, Medium: 10, Low: 0 }[d.custom_urgency || "Medium"];
		const rest = flt(d.custom_score) - val - (urg == null ? 10 : urg);
		const split = { 13: [8, 5], 25: [20, 5], 28: [8, 20], 40: [20, 20] }[rest];
		return { v, val, urg: urg == null ? 10 : urg, split };
	};

	sv_register_fields({
		Customer: {
			custom_health: {
				f: HEALTH_F,
				calc: (d) => {
					const h = health(d);
					return h.parts.map((p) => [p.lbl, p.m ? `${e(p.m[0])} → +${p.pts}` : "no signal → +0"]).concat(rules([
						["Score ≥ 3 → Red", h.score >= 3], ["Score 1-2 → Amber", h.score >= 1 && h.score < 3], ["Score 0 → Green", h.score === 0],
					]), [["Result", `score ${n(h.score)} → ${b(e(d.custom_health || "-"))}`]]);
				},
			},
			custom_health_reason: {
				f: "Daily job: the signals that scored, joined with '; ' (overdue invoices with the oldest days overdue, repairs logged, contracts ending in 30 days, broken promises)",
				calc: (d) => [["Signals", e(d.custom_health_reason) || "none (Green)"]],
			},
		},
		Lead: {
			custom_score: {
				f: "Value (Est. Contract Value ≥ 50 L: 40, ≥ 20 L: 30, ≥ 5 L: 20, any: 10, none: 0) + Fit (Industry in Settings › Target Industries: 20, else 8) + History (a Customer with the same name as the Company exists: 20, else 5) + Urgency (High 20, Medium/blank 10, Low 0)",
				calc: (d) => {
					const p = lead_parts(d);
					return [
						["Value", `${c(p.v)} → ${p.val}`],
						["Urgency", `${e(d.custom_urgency || "Medium")} → ${p.urg}`],
						["Fit", p.split ? `${e(d.industry || "-")} → ${p.split[0]} (${p.split[0] === 20 ? "target industry" : "not a target industry"})` : `${e(d.industry || "-")}`],
						["History", p.split ? `${e(d.company_name || "-")} → ${p.split[1]} (${p.split[1] === 20 ? "existing customer" : "no customer of that name"})` : e(d.company_name || "-")],
						["Score", `${p.val} + ${p.split ? p.split[0] : "?"} + ${p.split ? p.split[1] : "?"} + ${p.urg} = ${b(n(d.custom_score))}`],
					];
				},
			},
			custom_tier: {
				f: "The Lead Tier Rule with the highest Min Score ≤ Lead Score",
				calc: (d) => [["Lead score", n(d.custom_score)], ["Tier", b(e(d.custom_tier || "-"))]],
			},
			custom_respond_by: {
				f: "Created On + the tier's Response Hours (Lead Tier Rule)",
				calc: (d) => {
					const h = d.custom_respond_by && d.creation ? hours(d.custom_respond_by, d.creation) : null;
					const ok = h != null && h >= 0 && h <= 720;
					return [["Tier", e(d.custom_tier || "-")], ["Created on", frappe.datetime.str_to_user(d.creation)],
						["Respond by", `${b(frappe.datetime.str_to_user(d.custom_respond_by))}${ok ? ` (= created + ${n(h)} h)` : " (worked from an earlier creation time; recalculated on the next save)"}`]];
				},
			},
			custom_visit_by: {
				f: "Created On (date) + the tier's Visit Within Days, only when the tier requires a site visit; else blank",
				calc: (d) => {
					if (!d.custom_visit_by) return [["Tier", e(d.custom_tier || "-")], ["Visit by", "no site visit required for this tier"]];
					const k = diff(d.custom_visit_by, day(d.creation)), ok = k >= 0 && k <= 60;
					return [["Tier", e(d.custom_tier || "-")], ["Created on", D(day(d.creation))],
						["Visit by", `${b(D(d.custom_visit_by))}${ok ? ` (= created + ${n(k)} days)` : " (worked from an earlier creation date; recalculated on the next save)"}`]];
				},
			},
		},
		Quotation: {},
		"Sales Order": {},
		"Billing Milestone": (() => {
			const base = (so) => flt(so.net_total) || flt(so.total);
			const rec = (so) => (so.custom_billing_schedule || []).filter((r) => r.milestone === "Monthly Instalment" && r.period_from && r.period_to);
			const label = (r) => `${e(r.milestone)}${r.period_from ? ` ${D(r.period_from)}–${D(r.period_to)}` : r.due_date ? ` (${D(r.due_date)})` : ""}`;
			const F = "Built from the Payment Terms Template (once, when terms and contract dates are set and the table is empty, or by 'Generate Billing Schedule'). One-time term: Percent = Invoice Portion. Recurring term: one row per month of the contract, Percent = Invoice Portion x days in the period / days in the contract";
			return {
				percent: {
					f: F,
					row: label,
					calc: (r, frm) => {
						const R = rec(frm.doc);
						if (r.milestone === "Monthly Instalment" && r.period_from && R.length > 1) {
							const tot = R.reduce((s, x) => s + diff(x.period_to, x.period_from) + 1, 0), dd = diff(r.period_to, r.period_from) + 1;
							return `${pc(sum(R, "percent"), 2)} x ${n(dd)} / ${n(tot)} days = ${b(pc(r.percent, 4))}`;
						}
						return `invoice portion of the term = ${b(pc(r.percent, 2))}`;
					},
				},
				amount: {
					f: "Order Net Total x Percent / 100 (recurring rows: Net Total x Invoice Portion / 100 x days in the period / days in the contract)",
					row: label,
					calc: (r, frm) => `${c(base(frm.doc))} x ${pc(r.percent, 4)} = ${c((base(frm.doc) * flt(r.percent)) / 100, 2)} → stored ${b(c(r.amount, 2))}`,
				},
			};
		})(),
		"Sales Invoice": (() => {
			const auto = (d) => !!d.custom_milestone_row;
			return {
				custom_charge_type: {
					f: "On invoices raised from a billing milestone: Monthly Instalment / Monthly Area-based → Rent; Mob/Demob → Mob/Demob; any other milestone → One-time Charge. Otherwise as entered.",
					calc: (d) => [["Raised from", auto(d) ? `billing milestone row ${e(d.custom_milestone_row)}` : "entered by hand"], ["Charge type", b(e(d.custom_charge_type || "-"))]],
				},
				custom_bill_from: {
					f: "Rent invoice from a milestone: the milestone's Period From, else its Due Date, else the order's Contract Start (area-based: the joint measurement's period)",
					calc: (d) => [["Raised from", auto(d) ? `billing milestone row ${e(d.custom_milestone_row)}` : "entered by hand"], ["Billing from", b(D(d.custom_bill_from))]],
				},
				custom_bill_to: {
					f: "Rent invoice from a milestone: the milestone's Period To, else Billing From + 1 month − 1 day (area-based: the joint measurement's period)",
					calc: (d) => {
						const exp = d.custom_bill_from ? frappe.datetime.add_days(frappe.datetime.add_months(d.custom_bill_from, 1), -1) : "";
						return [["Raised from", auto(d) ? `billing milestone row ${e(d.custom_milestone_row)}` : "entered by hand"],
							["Billing to", `${b(D(d.custom_bill_to))}${exp && exp === day(d.custom_bill_to) ? ` (= ${D(d.custom_bill_from)} + 1 month − 1 day)` : ""}`]];
					},
				},
			};
		})(),
	});
	sv_register_parents(["Sales Order"]);

	// ------------------------------------------------------------------ Project cost tracking (projects.py)
	const ACT = {
		Labour: "Qty: man-days on labour-contractor bills (Purchase Invoice lines on Labour accounts) + supervision Timesheet hours / 8. Amount: those bills + Timesheet cost, tagged to this project",
		Transport: "Qty: trips on transport bills (Purchase Invoice lines on Transport accounts) tagged to this project. Amount: those bills",
		Material: "Qty and amount: consumables bought for the site (Purchase Invoice lines on Material accounts) tagged to this project",
		"Equipment Hire": "Qty: equipment-hire Purchase Invoices tagged to this project. Amount: their line amounts (Equipment Hire accounts)",
		"Site Expenses": "Qty: submitted Expense Claims tagged to this project (+ site-overhead bills). Amount: sanctioned claim amounts + those bills",
	};
	const PL = "Progress p = days elapsed (to today, capped at the end date) / planned days, between 0 and 1. Recalculated on save and by the daily refresh of open shed projects";
	sv_register_fields({
		Project: {
			custom_progress_pct: { f: PL, calc: (d) => [["Progress", proj_p(d).txt], ["Stored", b(pc(d.custom_progress_pct))]] },
			custom_est_total: {
				f: "Σ Estimated Amount of the cost lines (Est. Qty x Est. Rate)",
				calc: (d) => [["Lines", (d.custom_cost_lines || []).map((l) => `${e(l.cost_head)} ${c(l.est_amount)}`).join(" + ") || "none"], ["Estimated cost", b(c(d.custom_est_total))]],
			},
			custom_budget_to_date: {
				f: "Σ Budget to Date of the cost lines (Estimated Amount x progress p)",
				note: PL,
				calc: (d) => {
					const p = proj_p(d);
					return [["Progress p", p.txt], ["Budget to date", `${c(d.custom_est_total)} x ${n(p.p * 100, 2)}% = ${b(c(d.custom_budget_to_date))}`]];
				},
			},
			custom_actual_total: {
				f: "Σ Actual Amount of the cost lines (documents tagged to this project: purchase bills, supervision timesheets and expense claims, see each line's Source)",
				calc: (d) => [["Lines", (d.custom_cost_lines || []).map((l) => `${e(l.cost_head)} ${c(l.actual_amount)}`).join(" + ") || "none"], ["Actual to date", b(c(d.custom_actual_total))]],
			},
		},
		"Project Cost Line": (() => {
			const lbl = (r) => e(r.cost_head || `Row ${r.idx}`);
			return {
				est_amount: { f: "Est. Qty x Est. Rate", row: lbl, calc: (r) => `${n(r.est_qty, 2)} x ${c(r.est_rate)} = ${b(c(r.est_amount))}` },
				actual_qty: { f: Object.entries(ACT).map(([k, v]) => `${k}: ${v.split(". Amount")[0].replace("Qty: ", "")}`).join("; "), row: lbl, calc: (r) => `${b(n(r.actual_qty, 2))} ${e(r.uom || "")}` },
				actual_amount: {
					f: "Σ of the submitted documents tagged to this project for the head: Purchase Invoice lines whose expense account has the head's Cost Category, plus Timesheet costing (Labour) or sanctioned Expense Claims (Site Expenses)",
					note: Object.entries(ACT).map(([k, v]) => `${k}: ${v}`).join(". "),
					row: lbl,
					calc: (r) => `${b(c(r.actual_amount))}${r.source ? ` · ${e(r.source)}` : ""}`,
				},
				actual_rate: { f: "Actual Amount / Actual Qty (0 when there is no qty)", row: lbl, calc: (r) => (flt(r.actual_qty) ? `${c(r.actual_amount)} / ${n(r.actual_qty, 2)} = ${b(c(r.actual_rate, 2))}` : `no qty → ${b(c(0))}`) },
				budget_qty_to_date: { f: "Est. Qty x progress p, rounded to 2 decimals", note: PL, row: lbl, calc: (r, frm) => `${n(r.est_qty, 2)} x ${n(proj_p(frm.doc).p * 100, 2)}% = ${b(n(r.budget_qty_to_date, 2))}` },
				budget_to_date: { f: "Estimated Amount x progress p", note: PL, row: lbl, calc: (r, frm) => `${c(r.est_amount)} x ${n(proj_p(frm.doc).p * 100, 2)}% = ${b(c(r.budget_to_date))}` },
				variance: { f: "Actual Amount − Budget to Date (positive = overspent)", row: lbl, calc: (r) => `${c(r.actual_amount)} − ${c(r.budget_to_date)} = ${b(c(r.variance))}` },
				variance_pct: { f: "Variance / Budget to Date x 100 (0 when there is no budget yet)", row: lbl, calc: (r) => (flt(r.budget_to_date) ? `${c(r.variance)} / ${c(r.budget_to_date)} x 100 = ${b(pc(r.variance_pct))}` : `no budget yet → ${b(pc(0))}`) },
				forecast: { f: "Actual Amount / progress p (cost at completion at the current burn rate; 0 before the start)", note: PL, row: lbl, calc: (r, frm) => {
					const p = proj_p(frm.doc).p;
					return p ? `${c(r.actual_amount)} / ${n(p * 100, 2)}% = ${b(c(r.forecast))}` : `not started → ${b(c(0))}`;
				} },
			};
		})(),
	});
	sv_register_parents(["Project"]);

	// ------------------------------------------------------------------ HR / stores (hr.py, ops.py)
	const GAPS = [
		["ID", (d) => d.custom_id_number], ["Bank details", (d) => d.bank_name && d.bank_ac_no], ["PF (UAN)", (d) => d.custom_uan], ["ESIC", (d) => d.custom_esic_no], ["Photo", (d) => d.image],
	];
	const EXP = [["custom_medical_expiry", "Medical"], ["custom_insurance_expiry", "Insurance"], ["custom_training_expiry", "Training"]];
	const gap_rows = (d) => {
		const ref = saved(d);
		return GAPS.map(([l, ok]) => [l, ok(d) ? "present" : b("missing → gap")]).concat(EXP.map(([f, l]) => [`${l} valid till`,
			!d[f] ? b("blank → gap") : d[f] < ref ? `${D(d[f])} < ${D(ref)} → ${b(l + " expired")}` : `${D(d[f])} ok`]));
	};
	const GF = "Gaps: ID Number, Bank Name + Bank A/C No, UAN (PF), ESIC No, Photo blank; Medical / Insurance / Safety Training validity blank, or before the save date ('… expired')";
	sv_register_fields({
		Employee: {
			custom_file_complete: { f: "Ticked when the worker file has no gaps. " + GF, note: "Recalculated when the employee is saved (as at the last save date).", calc: (d) => gap_rows(d).concat([["Result", d.custom_file_complete ? b("Complete") : b("Incomplete")]]) },
			custom_file_gaps: { f: GF, note: "Recalculated when the employee is saved (as at the last save date).", calc: (d) => gap_rows(d).concat([["File gaps", b(e(d.custom_file_gaps) || "none")]]) },
		},
		"Material Request": {
			custom_stock_checked: {
				f: "Purchase indents (when Settings › Stores Stock Check Required): for each item, free stock (actual − reserved) in every warehouse not named 'Site …'. Saving is blocked when that covers the qty, unless 'Purchase Despite Idle Stock' has a reason.",
				calc: (d) => [["Type", e(d.material_request_type)], ["Result", (e(d.custom_stock_check_note) || "-").replace(/\n/g, "<br>")]],
			},
		},
	});
})();
