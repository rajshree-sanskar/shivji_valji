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

// ---------------------------------------------------------------------------
// "How is this calculated" popups: one place for the logic behind each figure.
// ---------------------------------------------------------------------------
(function () {
	const row = (a, b) => `<tr><td style="width:30%;font-weight:600;vertical-align:top;padding:6px 10px">${a}</td><td style="padding:6px 10px;color:#374151">${b}</td></tr>`;
	const tbl = (rows) => `<table class="table table-bordered" style="font-size:12.5px;margin:8px 0">${rows.map((r) => row(r[0], r[1])).join("")}</table>`;
	const f = (t) => `<code style="background:#f4f5f6;color:#1f2328;padding:1px 5px;border-radius:4px">${t}</code>`;
	const p = (t) => `<p style="margin:6px 0;color:#374151">${t}</p>`;
	const h = (t) => `<div style="margin-top:12px;font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#5c636e">${t}</div>`;

	window.SV_LOGIC = {
		"Fleet Utilisation": {
			title: "Fleet Utilisation - how it is calculated",
			html:
				p("Every reusable item (bulk or serialised) is located through the stock ledger. The warehouse tells where each unit is:") +
				tbl([["Site ... warehouse", "On rent at a client site"], ["Yard / Stores", "Idle, available to rent"], ["Job Work ...", "With a job worker for repair or fabrication"], ["Goods In Transit", "Moving between yard and site"], ["Scrap and Loss", "Written off - not counted in the owned fleet"]]) +
				h("Columns") +
				tbl([
					["Owned Qty", f("Site + Yard + Job Work + In Transit") + " on the last day of the period"],
					["Utilisation Today %", f("On Rent Today / Owned Qty x 100")],
					["Qty-days on Rent", "For each day of the period, the quantity sitting at client sites, added up. 100 pipes on site for 30 days = 3,000 qty-days."],
					["Qty-days Owned", "For each day, the owned quantity, added up."],
					["Avg Utilisation (period) %", f("Qty-days on Rent / Qty-days Owned x 100") + " - time-weighted, so a unit that was on rent for half the period counts as half."],
					["Loss %", f("Scrap and Loss qty / (Owned + Scrap) x 100")],
				]) +
				h("Bulk vs serialised") +
				p("Bulk reusable items (pipes, clamps, tarpaulin rolls) are counted by quantity per warehouse, so utilisation is quantity-days. Serialised items (trusses, frames) use the same formula, one piece = one unit. When serial numbers are switched on for an item, each piece can also be followed unit by unit, with its own days on rent.") +
				p("Benchmark: equipment-rental companies target 65-75% time utilisation."),
		},
		"Rental Yield by Product": {
			title: "Rental Yield by Product - how it is calculated",
			html:
				p("One row per shed product. Sheds that are Live, on Extension or Closed are included; Planned sheds are not.") +
				tbl([
					["Live Sheds", "Count of sheds of this product with status Live or Extension"],
					["Area on Rent (sq ft)", "Sum of area of the live sheds"],
					["Contract Rate psf/mo", f("Σ (area x monthly rate per sq ft) / Σ area") + " - area-weighted average of the contracted rate"],
					["List Rate psf/mo", "Selling price of the product in the price list"],
					["Rate Realisation %", f("Contract Rate / List Rate x 100") + " - how much of the list price we actually get"],
					["Sq ft-months Rented", f("Σ area x months on rent") + "; months on rent = (today, or the end date if closed) - start date, in days / 30"],
					["Revenue Billed", "Net total of submitted rent invoices of these sheds"],
					["Actual Yield psf/mo", f("Revenue Billed / Sq ft-months Rented") + " - what each square foot really earned per month, after gaps and unbilled periods"],
					["Cost to Date", "Expenses booked on the sheds' cost centres (labour, transport, hire, material, site expenses)"],
					["Margin %", f("(Revenue Billed - Cost to Date) / Revenue Billed x 100")],
				]) +
				p("If Actual Yield is well below the Contract Rate, invoices are lagging behind the contract (unbilled months or disputes)."),
		},
		"Material Utilisation": {
			title: "Material Utilisation - how it is calculated",
			html: tbl([
				["Total Qty", "Stock of the item across all warehouses today"],
				["At Client Sites", "Stock in Site ... warehouses"],
				["In Yard", "Stock in Yard and Stores"],
				["In Transit / Job Work", f("Total - Sites - Yard")],
				["Utilisation %", f("At Client Sites / Total Qty x 100") + " (a snapshot of today; see Fleet Utilisation for the time-weighted figure)"],
				["Status", "65-75% On target; below 60% Idle stock - push for rental; above 75% Near stock-out - buy or refurbish"],
			]),
		},
		"Collection Efficiency and DSO": {
			title: "Collection Efficiency and DSO - how it is calculated",
			html: p("Submitted invoices of the last 12 months, per client.") + tbl([
				["Billed (12m)", "Net total of the invoices"],
				["Collected", f("Billed - outstanding share of each invoice")],
				["Collection %", f("Collected / Billed x 100")],
				["DSO (days)", f("Outstanding / Billed (12m) x 365") + " - days of sales still unpaid"],
				["Oldest Due", "Days since the due date of the oldest unpaid invoice"],
				["Rating", "DSO up to 30 Prompt payer, 31-60 Average, above 60 Slow - escalate"],
			]),
		},
		"Income to Maintenance Ratio": {
			title: "Income to Maintenance Ratio - how it is calculated",
			html: tbl([
				["Revenue Billed", "Rent billed on the shed to date"],
				["Repairs", "Labour + material cost of repairs logged on the shed"],
				["Upkeep", "Cost of upkeep entries (repair, repaint) for material from the shed"],
				["Ratio", f("Revenue Billed / (Repairs + Upkeep)") + " - rupees of rent earned per rupee of maintenance"],
				["Verdict", "Above 10x Excellent, 5-10x Healthy, below 5x Watch - high upkeep"],
			]),
		},
		"Shed Profitability": {
			title: "Shed Profitability - how it is calculated",
			html: tbl([
				["Revenue", "Net total of submitted invoices tagged to the shed"],
				["Cost (GL)", "All expense ledger entries on the shed's cost centre: labour, transport, equipment hire, material, site expenses"],
				["Margin", f("Revenue - Cost")],
				["Margin %", f("Margin / Revenue x 100")],
				["Budget / Used %", f("Cost / Budget x 100") + ", budget from the shed's cost-centre budget; OVERRUN when cost exceeds budget"],
			]),
		},
		"Estimated vs Actual Cost": {
			title: "Estimated vs Actual Cost - how it is calculated",
			html:
				p("Each shed project has cost lines entered at costing time: head, unit, estimated quantity and rate. They sit in the Costing tab of the Project. Actuals are the documents tagged to the project, so every figure can be traced to a bill, timesheet or claim (listed under Transactions behind the Actuals).") +
				tbl([
					["Labour", "Qty = man-days on labour-contractor bills + supervision Timesheet hours / 8. Amount = those bills + Timesheet cost"],
					["Transport", "Qty = trips on transport bills. Amount = those bills (Purchase Invoice lines on Transport accounts)"],
					["Material", "Qty and amount = consumables bought for the site (Purchase Invoice lines on Material accounts)"],
					["Equipment Hire", "Qty = hire bills. Amount = their line amounts (Equipment Hire accounts)"],
					["Site Expenses", "Qty = expense claims. Amount = sanctioned Expense Claim amounts"],
				]) +
				h("Columns") +
				tbl([
					["Est. Amount", f("Est. Qty x Est. Rate")],
					["Progress %", f("Days elapsed / (Expected End - Expected Start)") + ", capped at 100%"],
					["Budget Qty / Budget to Date", f("Estimate x Progress %") + " - what should have been used by today"],
					["Actual Rate", f("Actual Amount / Actual Qty")],
					["Variance", f("Actual Amount - Budget to Date") + ": positive = over-spend"],
					["Forecast at Completion", f("Actual Amount / Progress %") + " - where the head will land if the current pace continues"],
				]) +
				p("Example: labour estimated at 100 man-days x ₹1,000 = ₹1,00,000. At 40% progress the budget to date is 40 man-days / ₹40,000. If site reports show 46 man-days costing ₹47,000, the variance is ₹7,000 over, and the forecast is ₹1,17,500."),
		},
		"Contract Billing Schedule": {
			title: "Contract Billing Schedule - how it is built",
			html:
				p("The schedule is generated from the payment terms template on the Sales Order. Each term has a share of the contract value, a milestone and a trigger:") +
				tbl([
					["One-time term", "One milestone. Advance is due on the order date; event terms (material receipt, handover) fall due when the event is recorded."],
					["Recurring term", "Spread over the contract in monthly instalments. With calendar months, the first and last instalment are pro-rated by days."],
					["Instalment amount", f("Contract value x term % x (days in the instalment / days in the contract)")],
					["Invoice", "On the due date the daily job raises a draft invoice for that period at the PO rate, posted at the start of the period; revenue is spread over the period."],
				]) +
				p("Example: contract ₹10,00,000 from 16 Jan to 30 Jun (166 days), 70% recurring. January covers 16 days: 7,00,000 x 16/166 = ₹67,470; February covers 28 days: ₹1,18,072, and so on."),
		},
		"Rental Costing": {
			title: "Rental Costing - how each cost is calculated",
			html:
				p("All rates are per sq ft per month.") +
				tbl([
					["Depreciation", f("Purchase cost psf / Life in months")],
					["Refurbishment", f("Purchase cost x Refurb % / Life")],
					["Loss / damage", f("Purchase cost x Loss % / Life")],
					["Cost of money", f("Purchase cost x Cost of money % / 12")],
					["Material cost psf/mo", f("(Depreciation + Refurbishment + Loss + Cost of money) / Utilisation %") + " - idle time of the fleet is charged to the jobs that do go out"],
					["One-time costs", f("Mob/Demob + Labour + Transport + Consumables") + ", spread as " + f("one-time / (area x months)")],
					["Site overhead", f("Site overhead per month / area")],
					["Full cost psf/mo", f("Material cost + One-time spread + Site overhead")],
					["Floor price", f("Full cost x (1 + Floor margin %)")],
					["Target price", f("Full cost x (1 + Target margin %)")],
					["Contract value (target)", f("Target price x area x months")],
					["Pricing status", "Quoted rate ≥ target: At / Above Target. Between floor and target: Manager approval. Below floor: Director approval (a reason is mandatory)."],
					["NPV", "Cash schedule (advance %, then monthly receipts after payment days) discounted at the cost of money"],
				]),
		},
	};

	window.sv_info = function (key) {
		const l = window.SV_LOGIC[key];
		if (!l) return;
		const d = new frappe.ui.Dialog({ title: l.title, size: "large", fields: [{ fieldtype: "HTML", fieldname: "b" }] });
		d.fields_dict.b.$wrapper.html(`<div style="font-size:13px;line-height:1.5">${l.html}</div>`);
		d.show();
	};

	// reports: add the button once the report page is ready
	window.sv_report_info = function (report) {
		const key = report.report_name;
		if (!window.SV_LOGIC[key]) return;
		report.page.add_inner_button(__("How is this calculated"), () => window.sv_info(key));
	};
})();

// ---------------------------------------------------------------------------
// Column-level logic: an (i) on each calculated column header. Clicking it shows the
// formula and the calculation worked out for every row of the report.
// ---------------------------------------------------------------------------
(function () {
	const n = (v, d = 0) => format_number(flt(v), null, d);
	const c = (v) => format_currency(flt(v), "INR", 0);
	const pc = (v) => n(v, 1) + "%";
	const days = (a, b) => (a && b ? frappe.datetime.get_diff(b, a) + 1 : 0);

	// per report: label of a row, and per fieldname: formula text + worked calculation for one row
	window.SV_COLS = {
		"Fleet Utilisation": {
			row: (r) => `${r.item} ${r.name || ""}`,
			cols: {
				total: { f: "Site + Yard + Job Work + In Transit (last day of period). Bulk items (poles, tarpaulin, sheets) are counted by quantity; serialised items (trusses) piece by piece, each Serial No being one unit. The same formulas then apply to both", calc: (r) => `${n(r.deployed)} + ${n(r.idle)} + ${n(r.jw)} + ${n(r.total - r.deployed - r.idle - r.jw)} = ${n(r.total)}` },
				util: { f: "On Rent Today / Owned Qty x 100", calc: (r) => `${n(r.deployed)} / ${n(r.total)} x 100 = ${pc(r.util)}` },
				qd_rent: { f: "Σ over each day of the period: qty at client sites that day", calc: (r) => `${n(r.qd_rent)} qty-days (≈ ${n(r.qd_rent / Math.max(r.period_days || 1, 1))} units on rent on an average day)` },
				qd_owned: { f: "Σ over each day of the period: qty owned that day", calc: (r) => `${n(r.qd_owned)} qty-days (≈ ${n(r.qd_owned / Math.max(r.period_days || 1, 1))} units owned on an average day)` },
				avg_util: { f: "Qty-days on Rent / Qty-days Owned x 100", calc: (r) => `${n(r.qd_rent)} / ${n(r.qd_owned)} x 100 = ${pc(r.avg_util)}` },
				lossp: { f: "Scrap & Loss qty / (Owned + Scrap & Loss) x 100", calc: (r) => `${n(r.loss)} / (${n(r.total)} + ${n(r.loss)}) x 100 = ${pc(r.lossp)}` },
				value: { f: "Σ stock value of the item in all warehouses (valuation rate x qty)", calc: (r) => c(r.value) },
			},
		},
		"Rental Yield by Product": {
			row: (r) => `${r.product} ${r.name || ""}`,
			cols: {
				rate: { f: "Σ (area x contract rate psf/mo) / Σ area, over the product's sheds", calc: (r) => `area-weighted average = ${c(r.rate)} per sq ft per month` },
				real: { f: "Contract Rate / List Rate x 100", calc: (r) => `${c(r.rate)} / ${c(r.list)} x 100 = ${pc(r.real)}` },
				sqm: { f: "Σ area x months on rent (start date to today, or to end date if closed; days / 30)", calc: (r) => `${n(r.sqm)} sq ft-months` },
				yld: { f: "Revenue Billed / Sq ft-months Rented", calc: (r) => `${c(r.rev)} / ${n(r.sqm)} = ${c(r.yld)} per sq ft per month` },
				margin: { f: "(Revenue Billed - Cost to Date) / Revenue Billed x 100", calc: (r) => `(${c(r.rev)} - ${c(r.cost)}) / ${c(r.rev)} x 100 = ${pc(r.margin)}` },
			},
		},
		"Material Utilisation": {
			row: (r) => `${r.item} ${r.name || ""}`,
			cols: {
				other: { f: "Total Qty - At Client Sites - In Yard", calc: (r) => `${n(r.total)} - ${n(r.deployed)} - ${n(r.yard)} = ${n(r.other)}` },
				util: { f: "At Client Sites / Total Qty x 100", calc: (r) => `${n(r.deployed)} / ${n(r.total)} x 100 = ${pc(r.util)}` },
				status: { f: "65-75% On target; below 60% Idle stock; 60-65% Healthy; above 75% Near stock-out", calc: (r) => `${pc(r.util)} → ${r.status}` },
			},
		},
		"Collection Efficiency and DSO": {
			row: (r) => r.customer,
			cols: {
				paid: { f: "Billed - outstanding share of each invoice (last 12 months)", calc: (r) => `${c(r.billed)} - outstanding = ${c(r.paid)}` },
				eff: { f: "Collected / Billed x 100", calc: (r) => `${c(r.paid)} / ${c(r.billed)} x 100 = ${pc(r.eff)}` },
				dso: { f: "Outstanding / Billed (12m) x 365", calc: (r) => `${c(r.out)} / ${c(r.billed)} x 365 = ${n(r.dso)} days` },
				rating: { f: "DSO ≤ 30 Prompt payer; 31-60 Average; > 60 Slow - escalate", calc: (r) => `${n(r.dso)} days → ${r.rating}` },
			},
		},
		"Income to Maintenance Ratio": {
			row: (r) => `${r.shed} ${r.customer || ""}`,
			cols: {
				maint: { f: "Repairs + Upkeep", calc: (r) => `${c(r.rep)} + ${c(r.upk)} = ${c(r.maint)}` },
				ratio: { f: "Revenue Billed / Maintenance Total", calc: (r) => (r.maint ? `${c(r.rev)} / ${c(r.maint)} = ${n(r.ratio, 1)}x` : "no maintenance cost yet") },
				verdict: { f: "> 10x Excellent; 5-10x Healthy; < 5x Watch", calc: (r) => `${n(r.ratio, 1)}x → ${r.verdict}` },
			},
		},
		"Shed Profitability": {
			row: (r) => `${r.name} ${r.customer || ""}`,
			cols: {
				margin: { f: "Revenue - Cost (GL)", calc: (r) => `${c(r.revenue)} - ${c(r.cost)} = ${c(r.margin)}` },
				mpct: { f: "Margin / Revenue x 100", calc: (r) => `${c(r.margin)} / ${c(r.revenue)} x 100 = ${pc(r.mpct)}` },
				used: { f: "Cost / Budget x 100", calc: (r) => (r.budget ? `${c(r.cost)} / ${c(r.budget)} x 100 = ${pc(r.used)}` : "no budget set") },
			},
		},
		"Estimated vs Actual Cost": {
			row: (r) => `${r.shed} · ${r.head}`,
			cols: {
				est_amount: { f: "Est. Qty x Est. Rate", calc: (r) => `${n(r.est_qty, 2)} x ${c(r.est_rate)} = ${c(r.est_amount)}` },
				progress: { f: "Days elapsed / (Expected End - Expected Start), max 100%", calc: (r) => pc(r.progress) },
				bqty: { f: "Est. Qty x Progress %", calc: (r) => `${n(r.est_qty, 2)} x ${pc(r.progress)} = ${n(r.bqty, 2)}` },
				budget: { f: "Est. Amount x Progress %", calc: (r) => `${c(r.est_amount)} x ${pc(r.progress)} = ${c(r.budget)}` },
				actual_rate: { f: "Actual Amount / Actual Qty", calc: (r) => (r.actual_qty ? `${c(r.actual)} / ${n(r.actual_qty, 2)} = ${c(r.actual_rate)}` : "no quantity logged yet") },
				variance: { f: "Actual Amount - Budget to Date (positive = over-spend)", calc: (r) => `${c(r.actual)} - ${c(r.budget)} = ${c(r.variance)}` },
				vpct: { f: "Variance / Budget to Date x 100", calc: (r) => `${c(r.variance)} / ${c(r.budget)} x 100 = ${pc(r.vpct)}` },
				forecast: { f: "Actual Amount / Progress %", calc: (r) => `${c(r.actual)} / ${pc(r.progress)} = ${c(r.forecast)}` },
				status: { f: "Variance % > 10 Over budget; 0-10 Watch; ≤ 0 Within budget", calc: (r) => `${pc(r.vpct)} → ${r.status}` },
			},
		},
		"Contract Billing Schedule": {
			row: (r) => `${r.so} #${r.idx} ${r.milestone}`,
			cols: {
				days: { f: "Period To - Period From + 1", calc: (r) => (r.pf ? `${r.pf} to ${r.pt} = ${days(r.pf, r.pt)} days` : "one-time milestone") },
				pct: { f: "One-time: term %. Instalment: recurring term % x (days in period / days in contract)", calc: (r) => pc(r.pct) },
				amount: { f: "Order value (before tax) x % of Contract", calc: (r) => `${c(r.base)} x ${n(r.pct, 3)}% = ${c(r.amount)}` },
			},
		},
	};

	const show = (report, fieldname, label) => {
		const spec = window.SV_COLS[report], col = spec.cols[fieldname];
		const rows = (frappe.query_report.data || []).filter((r) => r && typeof r === "object" && !r.is_total_row);
		const body = rows.map((r) => `<tr><td style="padding:5px 10px;white-space:nowrap">${frappe.utils.escape_html(spec.row(r) || "")}</td><td style="padding:5px 10px">${col.calc(r)}</td></tr>`).join("");
		const d = new frappe.ui.Dialog({ title: label, size: "large", fields: [{ fieldtype: "HTML", fieldname: "b" }] });
		d.fields_dict.b.$wrapper.html(`<div style="font-size:13px">
			<div style="margin-bottom:8px"><b>Formula:</b> <code style="background:#f4f5f6;color:#1f2328;padding:2px 6px;border-radius:4px">${col.f}</code></div>
			<div style="max-height:60vh;overflow:auto"><table class="table table-bordered" style="font-size:12.5px"><thead><tr><th>Row</th><th>Calculation</th></tr></thead><tbody>${body}</tbody></table></div></div>`);
		d.show();
	};

	const inject = (dt) => {
		const report = frappe.query_report && frappe.query_report.report_name;
		const spec = window.SV_COLS[report];
		if (!spec || !dt) return;
		dt.getColumns().forEach((col) => {
			const fn = col.docfield ? col.docfield.fieldname : col.id;
			if (!spec.cols[fn]) return;
			const cell = dt.wrapper.querySelector(`.dt-cell__content--header-${col.colIndex}`);
			if (!cell || cell.querySelector(".sv-col-info")) return;
			const i = document.createElement("span");
			i.className = "sv-col-info";
			i.title = __("How is this calculated");
			i.innerHTML = "&#9432;";
			i.style.cssText = "cursor:pointer;margin-left:5px;color:#f7931e;font-size:13px;font-weight:600;flex-shrink:0";
			i.addEventListener("mousedown", (e) => e.stopPropagation());
			i.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); show(report, fn, `${col.docfield ? col.docfield.label : col.content}: how it is calculated`); });
			// label first (shrinks with an ellipsis), then the icon, which always stays visible
			const txt = [...cell.childNodes].find((x) => x.nodeType === 3 && x.textContent.trim());
			let lab = cell.querySelector(".sv-col-label");
			if (!lab && txt) {
				lab = document.createElement("span");
				lab.className = "sv-col-label";
				lab.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0";
				lab.textContent = txt.textContent.trim();
				cell.replaceChild(lab, txt);
			}
			cell.style.display = "flex"; cell.style.alignItems = "center";
			if (cell.style.justifyContent === "" && getComputedStyle(cell).textAlign === "right") cell.style.justifyContent = "flex-end";
			lab ? lab.after(i) : cell.appendChild(i);
		});
	};

	// Row-wise logic: an (i) at the start of every data row opens that row's own working,
	// one line per calculated column with the formula and this row's numbers.
	const showRow = (report, row) => {
		const spec = window.SV_COLS[report];
		const cols = (frappe.query_report.columns || []);
		const lab = (fn) => { const c = cols.find((x) => (x.fieldname || x.id) === fn); return c ? (c.label || c.name || fn) : fn; };
		const body = Object.keys(spec.cols).map((fn) => {
			let t = ""; try { t = spec.cols[fn].calc(row); } catch (e) { t = ""; }
			if (t == null || t === "" || t === "-") return "";
			return `<tr><td style="padding:5px 10px;white-space:nowrap;font-weight:600">${frappe.utils.escape_html(lab(fn))}</td><td style="padding:5px 10px"><code style="background:#f4f5f6;color:#1f2328;padding:1px 5px;border-radius:4px;white-space:normal">${spec.cols[fn].f}</code></td><td style="padding:5px 10px">${t}</td></tr>`;
		}).join("");
		const d = new frappe.ui.Dialog({ title: `${spec.row(row) || __("Row")}: how this row is calculated`, size: "large", fields: [{ fieldtype: "HTML", fieldname: "b" }] });
		d.fields_dict.b.$wrapper.html(`<div style="font-size:13px"><div style="max-height:65vh;overflow:auto"><table class="table table-bordered" style="font-size:12.5px"><thead><tr><th>Column</th><th>Formula</th><th>This row</th></tr></thead><tbody>${body || `<tr><td colspan="3">${__("Nothing is calculated on this row.")}</td></tr>`}</tbody></table></div></div>`);
		d.show();
	};

	const injectRows = (dt) => {
		const report = frappe.query_report && frappe.query_report.report_name;
		const spec = window.SV_COLS[report];
		if (!spec || !dt || !dt.wrapper) return;
		const data = (dt.datamanager && dt.datamanager.data) || frappe.query_report.data || [];
		dt.wrapper.querySelectorAll(".dt-scrollable .dt-cell--col-1").forEach((cell) => {
			if (cell.querySelector(".sv-row-info")) return;
			const ri = parseInt(cell.getAttribute("data-row-index"), 10);
			const row = data[ri];
			if (!row || typeof row !== "object" || row.is_total_row || Array.isArray(row)) return;
			const content = cell.querySelector(".dt-cell__content");
			if (!content) return;
			const i = document.createElement("span");
			i.className = "sv-row-info";
			i.title = __("How is this row calculated");
			i.innerHTML = "&#9432;";
			i.style.cssText = "cursor:pointer;margin-right:5px;color:#f7931e;font-size:12px;font-weight:600";
			i.addEventListener("mousedown", (e) => e.stopPropagation());
			i.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); showRow(report, row); });
			content.insertBefore(i, content.firstChild);
		});
	};

	// report settings use this as after_datatable_render; header cells re-render on sort/resize, so watch them
	window.sv_cols_hook = function (dt) {
		inject(dt); injectRows(dt);
		const head = dt.wrapper.querySelector(".dt-header");
		if (head && !head._svObs) {
			head._svObs = new MutationObserver(() => inject(dt));
			head._svObs.observe(head, { childList: true, subtree: true });
		}
		const bd = dt.wrapper.querySelector(".dt-scrollable");
		if (bd && !bd._svObs) {
			bd._svObs = new MutationObserver(() => injectRows(dt));
			bd._svObs.observe(bd, { childList: true, subtree: true });
		}
	};
})();

// ---------------------------------------------------------------------------
// Field-level logic on forms: an (i) after the label of every calculated field.
// Specs are registered with window.sv_register_fields({ "DocType": { fieldname: spec } }).
//   spec = { f: "formula text", note: "optional extra line",
//            calc: (doc, frm) => [[step, text], ...]  (or a plain string) }
// A spec registered on a child DocType puts the (i) on that column header of every
// table of that type, and the popup lists the calculation for each row:
//   calc: (row, frm) => "text"          and optionally  row: (row) => "row label"
// ---------------------------------------------------------------------------
(function () {
	window.SV_FIELDS = window.SV_FIELDS || {};
	window.sv_n = (v, d = 0) => format_number(flt(v), null, d);
	window.sv_c = (v, d = 0) => format_currency(flt(v), "INR", d);
	window.sv_pc = (v, d = 1) => format_number(flt(v), null, d) + "%";
	window.sv_d = (v) => (v ? frappe.datetime.str_to_user(v) : "-");

	const ICON_CSS = { cursor: "pointer", marginLeft: "5px", color: "#f7931e", fontSize: "13px", fontWeight: 600 };
	const esc = (s) => frappe.utils.escape_html(String(s == null ? "" : s));

	const dialog = (title, spec, body, frm) => {
		const d = new frappe.ui.Dialog({ title: `${title}: how it is calculated`, size: "large", fields: [{ fieldtype: "HTML", fieldname: "b" }] });
		d.fields_dict.b.$wrapper.html(`<div style="font-size:13px">
			<div style="margin-bottom:8px"><b>Formula:</b> <code style="background:#f4f5f6;color:#1f2328;padding:2px 6px;border-radius:4px;white-space:normal">${spec.f}</code></div>
			${spec.note ? `<div style="margin-bottom:8px;color:#5c636e">${spec.note}</div>` : ""}
			${body}
			${frm && frm.is_dirty() ? `<div style="color:#c73a28;margin-top:6px">Unsaved changes: save to recalculate these values.</div>` : ""}</div>`);
		d.show();
	};
	const table = (head, rows) => `<div style="max-height:60vh;overflow:auto"><table class="table table-bordered" style="font-size:12.5px">
		<thead><tr><th>${head[0]}</th><th>${head[1]}</th></tr></thead><tbody>${rows
			.map(([a, b]) => `<tr><td style="padding:6px 10px;white-space:nowrap;color:#5c636e">${a}</td><td style="padding:6px 10px">${b}</td></tr>`)
			.join("")}</tbody></table></div>`;

	const show_field = (frm, fn, spec) => {
		let out;
		try { out = spec.calc ? spec.calc(frm.doc, frm) : null; } catch (e) { out = "Value not available yet"; }
		const body = !out ? "" : typeof out === "string" ? `<div>${out}</div>` : table(["Step", `Calculation (${esc(frm.doc.name)})`], out);
		dialog(__(frm.fields_dict[fn].df.label), spec, body, frm);
	};

	const show_column = (frm, table_fn, child_dt, fn, spec) => {
		const rows = (frm.doc[table_fn] || []).map((r) => {
			let t;
			try { t = spec.calc ? spec.calc(r, frm) : ""; } catch (e) { t = "-"; }
			return [spec.row ? spec.row(r) : `Row ${r.idx}`, t];
		});
		const df = frappe.meta.get_docfield(child_dt, fn, frm.doc.name) || { label: fn };
		dialog(__(df.label), spec, rows.length ? table(["Row", "Calculation"], rows) : "<div>No rows yet.</div>", frm);
	};

	const icon = (onclick) =>
		$(`<span class="sv-field-info" title="${__("How is this calculated")}">&#9432;</span>`)
			.css(ICON_CSS)
			.on("mousedown", (e) => e.stopPropagation())
			.on("click", (e) => { e.preventDefault(); e.stopPropagation(); onclick(); });

	const inject = (frm) => {
		const own = window.SV_FIELDS[frm.doctype] || {};
		Object.keys(own).forEach((fn) => {
			const f = frm.fields_dict[fn];
			if (!f || !f.$wrapper) return;
			const label = f.$wrapper.find(".control-label").first();
			if (!label.length || label.find(".sv-field-info").length) return;
			icon(() => show_field(frm, fn, own[fn])).appendTo(label);
		});
		// child tables: an (i) on each calculated column header
		(frm.meta.fields || []).filter((df) => df.fieldtype === "Table" && window.SV_FIELDS[df.options]).forEach((df) => {
			const grid = frm.fields_dict[df.fieldname] && frm.fields_dict[df.fieldname].grid;
			if (!grid || !grid.wrapper) return;
			const specs = window.SV_FIELDS[df.options];
			const paint = () => {
				Object.keys(specs).forEach((fn) => {
					grid.wrapper.find(`.grid-heading-row [data-fieldname="${fn}"]`).each(function () {
						const col = $(this).find(".static-area").length ? $(this).find(".static-area").first() : $(this);
						if (col.find(".sv-field-info").length) return;
						icon(() => show_column(frm, df.fieldname, df.options, fn, specs[fn])).appendTo(col);
					});
				});
			};
			paint();
			const el = grid.wrapper.get(0);
			if (el && !el._svObs) {
				el._svObs = new MutationObserver(() => { el._svObs.disconnect(); paint(); el._svObs.observe(el, { childList: true, subtree: true }); });
				el._svObs.observe(el, { childList: true, subtree: true });
			}
		});
	};

	const hooked = {};
	const hook = (dt) => {
		if (hooked[dt]) return;
		hooked[dt] = 1;
		const run = (frm) => { inject(frm); setTimeout(() => inject(frm), 400); };
		frappe.ui.form.on(dt, { refresh: run, after_save: run, onload_post_render: run });
	};
	window.sv_register_fields = function (specs) {
		Object.entries(specs).forEach(([dt, fields]) => {
			window.SV_FIELDS[dt] = Object.assign(window.SV_FIELDS[dt] || {}, fields);
			hook(dt);
		});
	};
	// a child-table spec needs its parent form hooked: list the parents here
	window.sv_register_parents = function (parents) { parents.forEach(hook); };

	// report specs from other files: window.sv_register_cols({ "Report Name": { row, cols } })
	window.sv_register_cols = function (specs) {
		Object.entries(specs).forEach(([r, s]) => {
			const cur = window.SV_COLS[r];
			window.SV_COLS[r] = cur ? { row: s.row || cur.row, cols: Object.assign(cur.cols, s.cols) } : s;
		});
	};
})();
