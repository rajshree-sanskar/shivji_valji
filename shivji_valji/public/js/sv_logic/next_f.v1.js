// Column-level "how is this calculated" specs: Project KPI Tracker, TDS Reconciliation, Estimated vs Actual Cost (Consumption %).
(function () {
	if (!window.sv_register_cols) return;
	const n = sv_n, c = sv_c, pc = sv_pc;
	const d = (v) => (v ? sv_d(v) : "-");
	const unit = (r) => (r.uom && r.uom !== "%" ? ` ${r.uom}` : r.uom === "%" ? "%" : "");
	const kpi_row = (r) => `${r.project} · ${r.kpi}`;
	const tds_row = (r) => `${r.month} · ${r.supplier} · ${r.section || r.category}`;

	window.sv_register_cols({
		"Project KPI Tracker": {
			row: kpi_row,
			cols: {
				budgeted: { f: "Estimated quantity on the Project cost line: Labour = man-days, Transport = trips, Material = units. Execution progress: 100 (%)", calc: (r) => `${n(r.budgeted, 2)}${unit(r)} planned for the whole project` },
				actual: { f: "Actual quantity on the same cost line (bills and timesheets tagged to the project). Execution progress: Progress % of the project", calc: (r) => `${n(r.actual, 2)}${unit(r)} recorded to date` },
				consumption: { f: "Actual / Budgeted x 100", calc: (r) => (flt(r.budgeted) ? `${n(r.actual, 2)} / ${n(r.budgeted, 2)} x 100 = ${pc(r.consumption)}` : "no budget → 0%") },
				progress: { f: "Days elapsed since Expected Start / planned days (Expected Start to Expected End), capped at 100%", calc: (r) => `${pc(r.progress)} of the planned period has elapsed` },
				variance: { f: "Actual - Budget to date, where Budget to date = Budgeted x Progress %", calc: (r) => (r.kpi === "Execution progress" ? "progress is the time-based measure itself → 0" : `${n(r.actual, 2)} - (${n(r.budgeted, 2)} x ${pc(r.progress)} = ${n(r.btd, 2)}) = ${n(r.variance, 2)}`) },
				status: { f: "Variance / Budget to date: above 10% = Over, above 0% = Watch, otherwise On track (same thresholds as Estimated vs Actual Cost)", calc: (r) => (flt(r.btd) && r.kpi !== "Execution progress" ? `${pc((r.variance / r.btd) * 100)} → ${r.status}` : `${r.status}`) },
			},
		},
		"Estimated vs Actual Cost": {
			cols: {
				cons: { f: "Actual Qty / Est. Qty x 100", calc: (r) => (flt(r.est_qty) ? `${n(r.actual_qty, 2)} / ${n(r.est_qty, 2)} x 100 = ${pc(r.cons)}` : "no estimated quantity → 0%") },
			},
		},
		"TDS Reconciliation": {
			row: tds_row,
			cols: {
				taxable: { f: "Σ taxable amount of the Tax Withholding entries on submitted Purchase Invoices with Apply Tax Withholding, for the supplier, category and posting month", calc: (r) => `${c(r.taxable)} taxable in ${r.month}` },
				deducted: { f: "Σ withholding amount of the same entries (equals the credit to TDS Payable on those invoices)", calc: (r) => `${c(r.deducted)} deducted in ${r.month}` },
				paid: { f: "TDS deposited: debits less credits on the TDS Payable account from Journal and Payment Entries, applied to the oldest deducted months first; within a month shared in proportion to TDS deducted", calc: (r) => `${c(r.deducted)} deducted, ${c(r.paid)} of it covered by deposits` },
				balance: { f: "TDS Deducted - TDS Paid", calc: (r) => `${c(r.deducted)} - ${c(r.paid)} = ${c(r.balance)}` },
				due: { f: "Statutory deposit date: 7th of the month following the deduction month (30 April for deductions made in March)", calc: (r) => `deducted in ${r.month} → due ${d(r.due)}` },
				overdue: { f: "Today - Due Date while a balance is payable, otherwise 0", calc: (r) => (flt(r.balance) > 0.5 ? (r.overdue ? `today - ${d(r.due)} = ${n(r.overdue)} days` : `due ${d(r.due)}, not yet late`) : "nothing payable → 0") },
				status: { f: "Balance Payable nil = Paid; else Overdue if today is after the Due Date, otherwise Due", calc: (r) => `${c(r.balance)} payable, due ${d(r.due)} → ${r.status}` },
				pan_flag: { f: "Missing if the Supplier record has no PAN, otherwise OK", calc: (r) => (r.pan_flag === "Missing" ? "no PAN on the supplier: tax is deducted at the higher rate (section 206AA); update the PAN on the Supplier" : "PAN recorded") },
			},
		},
	});
})();
