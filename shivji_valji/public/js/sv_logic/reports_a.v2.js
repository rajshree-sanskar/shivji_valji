// Column-level "how is this calculated" specs for script reports (set A).
// Registered into window.SV_COLS via sv_register_cols; drawn by window.sv_cols_hook (shivji.v7.js).
(function () {
	const n = sv_n, c = sv_c, pc = sv_pc;
	const d = (v) => (v ? sv_d(v) : "-");
	const cnt = (v, one, many) => `${n(v)} ${flt(v) === 1 ? one : many || one + "s"}`;
	const list = (s) => (s ? String(s).split(", ").filter((x) => x).length : 0);

	window.sv_register_cols({
		"Attendance Reconciliation": {
			row: (r) => `${r.name} · ${r.shed} · ${d(r.date)}`,
			cols: {
				sup: { f: "Count of crew rows ticked Present on the Site Daily Report (the headcount typed by the supervisor is kept only if no row is ticked)", calc: (r) => `${cnt(r.sup, "person", "people")} present as per supervisor` },
				sysc: { f: "Count of crew rows whose employee has a submitted Attendance with status Present on the report date", calc: (r) => `${cnt(r.sysc, "person", "people")} marked Present in the attendance app` },
				var: { f: "Crew rows ticked Present - Attendance-app Headcount (positive = supervisor shows more people than the app)", calc: (r) => (flt(r.sup) - flt(r.sysc) === flt(r.var) ? `${n(r.sup)} - ${n(r.sysc)} = ${n(r.var)}` : `${n(flt(r.var) + flt(r.sysc))} ticked present - ${n(r.sysc)} = ${n(r.var)} (Supervisor Headcount ${n(r.sup)} was typed in by hand, not from crew ticks)`) },
				locked: { f: "Yes if any Attendance Lock period (From Date ≤ report date ≤ To Date) covers the report date", calc: (r) => (r.locked ? `${d(r.date)} falls inside a locked payroll period → Locked` : `no Attendance Lock covers ${d(r.date)} → Open`) },
			},
		},
		"Auction Analytics": {
			row: (r) => `${r.name} ${r.customer || ""}`,
			cols: {
				rounds: { f: "Count of Auction Round rows on the Reverse Auction", calc: (r) => cnt(r.rounds, "round") },
				our_bid: { f: "Our bid in the last round (highest Round No)", calc: (r) => (r.rounds ? `round ${n(r.rounds)} bid = ${c(r.our_bid, 2)}` : "no rounds recorded → 0") },
				l1: { f: "Final L1 Price on the auction; if blank, the L1 price of the last round", calc: (r) => (flt(r.final_l1_price) ? `Final L1 on the auction = ${c(r.l1, 2)}` : r.rounds ? `no Final L1 set → last round L1 = ${c(r.l1, 2)}` : "no Final L1 and no rounds → 0") },
				gap: { f: "(Our Final Bid - Final L1 Price) / Final L1 Price x 100 (0 if the auction has no Final L1 Price)", calc: (r) => (flt(r.final_l1_price) ? `(${c(r.our_bid, 2)} - ${c(r.final_l1_price, 2)}) / ${c(r.final_l1_price, 2)} x 100 = ${pc(r.gap)}` : "no Final L1 Price on the auction → 0%") },
			},
		},
		"Billing Exceptions": {
			row: (r) => `${r.name} ${r.customer || ""}`,
			cols: {
				expected: { f: "Monthly Revenue of the shed x days the shed ran in the month / 30 (days = earlier of End Date and month end - later of Start Date and month start + 1)", calc: (r) => `${c(r.rev)} x ${n(r.days)} days / 30 = ${c(r.expected)}` },
				billed: { f: "Σ net total of non-return Sales Invoices (draft or submitted) for the shed with charge type Rent (or blank) whose bill-from / bill-to period overlaps the month; if that is zero, Σ net total of all non-return invoices of the shed posted in the month", calc: (r) => `${c(r.billed)} (${r.basis === "period" ? "rent invoices whose billing period overlaps the month" : "no rent invoice for the period, so invoices posted in the month"})` },
				gap: { f: "Expected Billing - Billed", calc: (r) => `${c(r.expected)} - ${c(r.billed)} = ${c(r.gap)}` },
				issue: { f: "Billed = 0 → No invoice for the period; Billed < Expected Billing x 0.98 → Under-billed (other sheds are not listed)", calc: (r) => (flt(r.billed) === 0 ? `Billed ${c(0)} → ${r.issue}` : `${c(r.billed)} < ${c(r.expected)} x 0.98 = ${c(r.expected * 0.98)} → ${r.issue}`) },
			},
		},
		"Billing Reconciliation": {
			row: (r) => r.month,
			cols: {
				expected: { f: "Σ over sheds (status not Planned) that ran in the month: Monthly Revenue x days run in the month / 30", calc: (r) => `${cnt(r.n_sheds, "shed")} pro-rated → ${c(r.expected)}` },
				billed: { f: "Σ net total of submitted non-return Sales Invoices posted in the month (all charge types)", calc: (r) => c(r.billed) },
				var: { f: "Billed - Expected Billing (positive = billed more than expected)", calc: (r) => `${c(r.billed)} - ${c(r.expected)} = ${c(r.var)}` },
				cn: { f: "Σ net total of submitted credit notes (return Sales Invoices) posted in the month", calc: (r) => c(r.cn) },
				reason: { f: "Credit-note reason used most often in the month", calc: (r) => (r.reason ? `${r.reason} (${cnt(r.reason_count, "credit note")})` : "no credit notes with a reason this month") },
			},
		},
		"Budget vs Actual by Shed": {
			row: (r) => `${r.shed} ${r.customer || ""}`,
			cols: {
				budget: { f: "Σ Budget Amount of the (non-cancelled) Budgets on the shed's cost centre", calc: (r) => c(r.budget) },
				actual: { f: "Σ (debit - credit) of GL Entries on Expense accounts booked to the shed's cost centre (cancelled entries excluded)", calc: (r) => c(r.actual) },
				var: { f: "Budget - Actual Cost (negative = over budget)", calc: (r) => `${c(r.budget)} - ${c(r.actual)} = ${c(r.var)}` },
				pct: { f: "Actual Cost / Budget x 100 (0 if no budget)", calc: (r) => (flt(r.budget) ? `${c(r.actual)} / ${c(r.budget)} x 100 = ${pc(r.pct)}` : "no budget set → 0%") },
				status: { f: "Utilised % > 100 Over budget; > 85 Watch (>85%); otherwise Within budget", calc: (r) => `${pc(r.pct)} → ${r.status}` },
			},
		},
		"Capacity Planning": {
			row: (r) => r.work,
			cols: {
				area: { f: "Lead: Area (sq ft) on the Lead. Sales Order: qty of the order's first item / 6", calc: (r) => (r.src === "Lead" ? `${n(r.area)} sq ft from the Lead` : `${n(r.area * 6)} / 6 = ${n(r.area)} sq ft`) },
				want: { f: "Lead: today + 14 days. Sales Order: Contract Start (today + 7 days if blank)", calc: (r) => (r.src === "Lead" ? `today + 14 days = ${d(r.want)}` : `contract start = ${d(r.want)}`) },
				cd: { f: "Area / (crew capacity sq ft per day x number of active Supervisors), rounded to 1 decimal", calc: (r) => `${n(r.area)} / (${n(r.cap)} x ${n(r.crews)}) = ${n(r.cd, 1)}` },
				mat: { f: "Yard stock qty x 10 + area of Live / Extension sheds whose End Date is on or before the Wanted Start", calc: (r) => `${n(r.yard)} (yard qty x 10) + ${n(r.mat - r.yard)} (sheds ending by ${d(r.want)}) = ${n(r.mat)}` },
				feas: { f: "Wanted Start if Material Available ≥ Area; otherwise the End Date of the later-ending shed at which yard + released area first covers the Area (Wanted Start if it never does)", calc: (r) => (flt(r.mat) >= flt(r.area) ? `${n(r.mat)} ≥ ${n(r.area)} → ${d(r.feas)} (wanted start)` : `${n(r.mat)} < ${n(r.area)} → ${d(r.feas)}`) },
				why: { f: "OK if Material Available ≥ Area; else 'Waiting for material to come free' if sheds ending later release enough, otherwise 'Material shortfall - procure / refurbish'; '; crew-limited peak' added when crew-days > 30", calc: (r) => `material ${n(r.mat)} vs area ${n(r.area)}, crew-days ${n(r.days_raw, 1)} → ${r.why}` },
			},
		},
		"Cash Flow Forecast": {
			row: (r) => r.month,
			cols: {
				inv: { f: "Σ outstanding of submitted Sales Invoices with an outstanding balance, placed in the month of (later of Due Date and today) + scenario collection delay", calc: (r) => `${cnt(r.n_inv, "invoice")} (delay ${n(r.delay)} days) → ${c(r.inv)}` },
				ms: { f: "Σ amount of un-invoiced Billing Milestones on submitted Sales Orders, placed in the month of (later of milestone due date (or contract end) and today) + 30 days + collection delay", calc: (r) => `${cnt(r.n_ms, "milestone")} (30 + ${n(r.delay)} days) → ${c(r.ms)}` },
				new: { f: "Renewals: for each Live / Extension shed ending before month k (k = 1-6 months ahead), Monthly Revenue x renewal rate %, collected 30 days + delay later. Plus new business in month k: sq ft per month x rate x k x 0.2", calc: (r) => `renewals ${c(r.ren)} (${cnt(r.n_ren, "shed-month")} at ${pc(r.renew_pct, 0)}) + new business ${c(r.nb)}${r.nb_k ? ` (${n(r.nb_sqft)} sq ft x ${c(r.nb_rate, 2)} x ${n(r.nb_k)} x 0.2)` : ""} = ${c(r.new)}` },
				net: { f: "Collections - Invoiced + Upcoming Milestones + Renewal / New Business - Overheads", calc: (r) => `${c(r.inv)} + ${c(r.ms)} + ${c(r.new)} - ${c(r.oh)} = ${c(r.net)}` },
				cum: { f: "Cumulative of the previous month + Net Cash of this month", calc: (r) => `${c(r.cum - r.net)} + ${c(r.net)} = ${c(r.cum)}` },
			},
		},
		"Client Scorecard": {
			row: (r) => r.customer,
			cols: {
				sheds: { f: "Count of the client's sheds with status Live or Extension", calc: (r) => cnt(r.sheds, "live shed") },
				rent: { f: "Σ Monthly Revenue of the client's Live / Extension sheds", calc: (r) => c(r.rent) },
				out: { f: "Σ outstanding amount of all submitted Sales Invoices of the client", calc: (r) => c(r.out) },
				margin: { f: "(Σ Revenue to Date - Σ Cost to Date) / Σ Revenue to Date x 100, over the live sheds", calc: (r) => (flt(r.rev) ? `(${c(r.rev)} - ${c(r.cost)}) / ${c(r.rev)} x 100 = ${pc(r.margin)}` : "no revenue yet → 0%") },
				expiry: { f: "Smallest Days to End among the live sheds (0 if none has an end date)", calc: (r) => (flt(r.exp_raw) === 999 ? "no end date on any live shed → 0" : `nearest expiry in ${n(r.expiry)} days`) },
				issues: { f: "Count of Site Issues on the live sheds that are not Closed", calc: (r) => cnt(r.issues, "open issue") },
				score: {
					f: "100 - min(35, Outstanding / Rent per month x 12) - (15 if next expiry < 30 days, 5 if < 60) - min(20, Open Issues x 5) + (5 if Margin % > 40); kept within 0-100 and rounded down",
					calc: (r) => {
						const po = Math.min(35, (flt(r.out) / Math.max(flt(r.rent), 1)) * 12), pe = r.exp_raw < 30 ? 15 : r.exp_raw < 60 ? 5 : 0, pi = Math.min(20, flt(r.issues) * 5), b = flt(r.margin) > 40 ? 5 : 0;
						return `100 - ${n(po, 1)} - ${pe} - ${pi} + ${b} = ${n(100 - po - pe - pi + b, 1)} → ${n(r.score)}`;
					},
				},
				health: { f: "Score ≥ 75 Green; 50-74 Amber; below 50 Red", calc: (r) => `${n(r.score)} → ${r.health}` },
			},
		},
		"Consumption vs Norm": {
			row: (r) => `${r.shed} · ${r.item}`,
			cols: {
				allowed: { f: "Shed area (sq ft) / 1000 x Norm per 1000 sq ft", calc: (r) => `${n(r.area)} / 1000 x ${n(r.norm, 2)} = ${n(r.allowed, 2)}` },
				issued: { f: "Σ qty of the item on all submitted Stock Entries tagged with the shed", calc: (r) => n(r.issued, 2) },
				var: { f: "Issued Qty - Allowed Qty (positive = over-consumed)", calc: (r) => `${n(r.issued, 2)} - ${n(r.allowed, 2)} = ${n(r.var, 2)}` },
				flag: { f: "Issued Qty > Allowed Qty x 1.05 → Over norm", calc: (r) => `${n(r.issued, 2)} vs ${n(r.allowed, 2)} x 1.05 = ${n(r.allowed * 1.05, 2)} → ${r.flag || "within norm"}` },
			},
		},
		"Control Exceptions": {
			row: (r) => `${r.typ} · ${r.party || ""}`,
			cols: {
				amt: {
					f: "Split bills: Σ grand total of the supplier's bills (each below the PO limit) posted within the split-bill window. Payment without PO: paid amount. Approval outside matrix: amount on the violation. Bank detail change: 0",
					calc: (r) => (r.typ === "Bills split under PO limit" ? `Σ of ${cnt(list(r.ref), "bill")} = ${c(r.amt)}` : r.typ === "Vendor bank detail changed" ? "not an amount → 0" : `${c(r.amt)} as recorded`),
				},
			},
		},
		"Cost of Money": {
			row: (r) => r.bucket,
			cols: {
				value: {
					f: "Idle stock: Σ stock value in Yard / Stores warehouses. Job workers: Σ stock value in Job Work warehouses. Overdue receivables: Σ outstanding of submitted Sales Invoices past their due date. TOTAL: sum of the three",
					calc: (r) => (r.bucket === "TOTAL" ? `sum of the three buckets = ${c(r.value)}` : c(r.value)),
				},
				annual_cost: { f: "Value Tied Up x cost of money % (Shivji Valji Settings)", calc: (r) => (r.bucket === "TOTAL" ? `sum of the three buckets = ${c(r.annual_cost)}` : `${c(r.value)} x ${pc(r.rate_pct)} = ${c(r.annual_cost)}`) },
				monthly_cost: { f: "Annual Cost / 12", calc: (r) => `${c(r.annual_cost)} / 12 = ${c(r.monthly_cost)}` },
			},
		},
		"Cross-sell Gaps": {
			row: (r) => `${r.customer} · ${r.pn || r.plant}`,
			cols: {
				buys: { f: "Distinct products of all sheds (any status) at the plant", calc: (r) => (r.buys && r.buys.indexOf("nothing") < 0 ? `${cnt(list(r.buys), "product")}: ${r.buys}` : "no sheds at this plant yet") },
				could: { f: "Rentable Shed Products not yet taken at the plant (first 5 alphabetically)", calc: (r) => `${cnt(list(r.could), "product")} not bought yet: ${r.could || "-"}` },
				opps: { f: "Count of Opportunities for the plant with status Open, Replied or Quotation", calc: (r) => cnt(r.opps, "open opportunity", "open opportunities") },
			},
		},
		"Customer 360": {
			row: (r) => r.customer,
			cols: {
				plants: { f: "Count of Client Plants of the client", calc: (r) => cnt(r.plants, "plant") },
				leads: { f: "Count of Leads with Company Name = client, status not Converted or Do Not Contact", calc: (r) => cnt(r.leads, "open lead") },
				quotes: { f: "Count of non-cancelled Quotations for the client with status Draft or Open", calc: (r) => cnt(r.quotes, "open quote") },
				sos: { f: "Count of submitted Sales Orders of the client", calc: (r) => cnt(r.sos, "sales order") },
				sheds: { f: "Count of the client's sheds with status Live or Extension", calc: (r) => cnt(r.sheds, "live shed") },
				area: { f: "Σ Area (sq ft) of the live sheds", calc: (r) => `${n(r.area)} sq ft over ${cnt(r.sheds, "live shed")}` },
				rental: { f: "Σ Monthly Revenue of the live sheds", calc: (r) => `${c(r.rental)} over ${cnt(r.sheds, "live shed")}` },
				expiring: { f: "Count of live sheds with Days to End ≤ 60 (includes sheds already past their end date)", calc: (r) => `${n(r.expiring)} of ${cnt(r.sheds, "live shed")}` },
				billed: { f: "Σ grand total (incl. taxes) of all submitted Sales Invoices of the client (returns reduce it)", calc: (r) => c(r.billed) },
				outstanding: { f: "Σ outstanding amount of all submitted Sales Invoices of the client", calc: (r) => (flt(r.billed) ? `${c(r.outstanding)} (${pc((flt(r.outstanding) / flt(r.billed)) * 100)} of billed)` : c(r.outstanding)) },
				repairs: { f: "Count of Shed Repair rows logged on the client's live sheds", calc: (r) => cnt(r.repairs, "repair") },
			},
		},
		"Daily Cost Tracker": {
			row: (r) => `${d(r.date)} · ${r.shed}`,
			cols: {
				labour: { f: "Σ (debit - credit) of GL Entries that day on Expense accounts with Cost Category Labour, booked to the shed's cost centre", calc: (r) => c(r.labour) },
				material: { f: "Σ (debit - credit) of GL Entries that day on Expense accounts with Cost Category Material, booked to the shed's cost centre", calc: (r) => c(r.material) },
				transport: { f: "Σ (debit - credit) of GL Entries that day on Expense accounts with Cost Category Transport, booked to the shed's cost centre", calc: (r) => c(r.transport) },
				equipment: { f: "Σ (debit - credit) of GL Entries that day on Expense accounts with Cost Category Equipment Hire, booked to the shed's cost centre", calc: (r) => c(r.equipment) },
				expense: { f: "Σ (debit - credit) of GL Entries that day on Expense accounts with Cost Category Expense, Other, blank or any other category, booked to the shed's cost centre", calc: (r) => c(r.expense) },
				total: { f: "Labour + Material + Transport + Equipment Hire + Expenses", calc: (r) => `${c(r.labour)} + ${c(r.material)} + ${c(r.transport)} + ${c(r.equipment)} + ${c(r.expense)} = ${c(r.total)}` },
			},
		},
		"Fleet on Rent Movement": {
			row: (r) => r.month,
			cols: {
				open: { f: "Count of sheds (any status) with Start Date ≤ the day before the month and End Date blank or on/after that day", calc: (r) => cnt(r.open, "shed") + " on rent at the start of the month" },
				new: { f: "Count of sheds whose Start Date falls in the month", calc: (r) => cnt(r.new, "shed") + " started" },
				end: { f: "Count of sheds whose End Date falls in the month", calc: (r) => cnt(r.end, "shed") + " ended" },
				close: { f: "Count of sheds (any status) with Start Date ≤ month end and End Date blank or on/after month end", calc: (r) => `${cnt(r.close, "shed")} on rent at month end (Opening + New - Ended = ${n(r.open)} + ${n(r.new)} - ${n(r.end)} = ${n(r.open + r.new - r.end)}${r.open + r.new - r.end !== r.close ? "; differs because a shed ending on the last day is counted both as Ended and as on rent at month end" : ""})` },
				net: { f: "New Starts - Ended", calc: (r) => `${n(r.new)} - ${n(r.end)} = ${n(r.net)}` },
				area: { f: "Σ Area (sq ft) of the sheds on rent at month end", calc: (r) => `${n(r.area)} sq ft over ${cnt(r.close, "shed")}` },
				rate: { f: "Σ (area x monthly rate psf) / Σ area, over the sheds on rent at month end", calc: (r) => (flt(r.area) ? `${c(r.rate * r.area)} / ${n(r.area)} = ${c(r.rate, 2)}` : "no area on rent → 0") },
			},
		},
		"Geographic Analysis": {
			row: (r) => r.state,
			cols: {
				leads: { f: "Count of Leads in the state", calc: (r) => cnt(r.leads, "lead") },
				won: { f: "Count of Quotations with status Ordered whose Client Plant is in the state", calc: (r) => cnt(r.won, "quote") + " won" },
				conv: { f: "Quotes Won / Enquiries x 100 (0 if no enquiries)", calc: (r) => (flt(r.leads) ? `${n(r.won)} / ${n(r.leads)} x 100 = ${pc(r.conv)}` : "no enquiries → 0%") },
				sheds: { f: "Count of all sheds (any status) at client plants in the state", calc: (r) => cnt(r.sheds, "shed") },
				m: { f: "Simple average of Margin % of those sheds", calc: (r) => `average over ${cnt(r.sheds, "shed")} = ${pc(r.m)}` },
				dist: { f: "Average Distance from Yard (km) of client plants in the state", calc: (r) => `${n(r.dist, 1)} km` },
			},
		},
		"Idle and Slow Moving Stock": {
			row: (r) => `${r.item} · ${r.wh}`,
			cols: {
				value: { f: "Stock value of the item in the warehouse (qty x valuation rate)", calc: (r) => (flt(r.qty) ? `${n(r.qty, 2)} x ${c(r.value / r.qty, 2)} = ${c(r.value)}` : c(r.value)) },
				last: { f: "Latest posting date of any stock ledger entry (in or out) for the item in this warehouse", calc: (r) => d(r.last) },
				days: { f: "Today - Last Movement (days)", calc: (r) => (r.last ? `today - ${d(r.last)} = ${n(r.days)} days` : "no movement recorded → 0") },
				carry: { f: "Value x cost of money % / 12", calc: (r) => `${c(r.value)} x ${pc(r.rate_pct)} / 12 = ${c(r.carry)}` },
			},
		},
		"In Transit Stock": {
			row: (r) => `${r.item} ${r.se || ""}`,
			cols: {
				qty: { f: "Current balance of the item in the Goods In Transit warehouse (all transfers in less transfers out; not only the Stock Entry shown)", calc: (r) => `${n(r.qty, 2)} in transit` },
				value: { f: "Stock value of that balance (qty x valuation rate)", calc: (r) => (flt(r.qty) ? `${n(r.qty, 2)} x ${c(r.value / r.qty, 2)} = ${c(r.value)}` : c(r.value)) },
			},
		},
		"Job Work Ageing and Challan": {
			row: (r) => `${r.name} · ${r.item_code}`,
			cols: {
				age_days: { f: "Today - Sent On (days)", calc: (r) => `today - ${d(r.posting_date)} = ${n(r.age_days)} days` },
				due_date: { f: "Sent On + 365 days", calc: (r) => `${d(r.posting_date)} + 365 days = ${d(r.due_date)}` },
				days_left: { f: "Return Due - today (days; negative = overdue)", calc: (r) => `${d(r.due_date)} - today = ${n(r.days_left)} days` },
				value: { f: "Qty x basic rate on the challan line (basic amount)", calc: (r) => (flt(r.qty) ? `${n(r.qty, 2)} x ${c(r.value / r.qty, 2)} = ${c(r.value)}` : c(r.value)) },
				carry: { f: "Value x cost of money % / 12", calc: (r) => `${c(r.value)} x ${pc(r.rate_pct)} / 12 = ${c(r.carry)}` },
				status: { f: "Days Left < 0 OVERDUE - ITC reversal risk; 0-59 Return due soon; 60 or more Within limit", calc: (r) => `${n(r.days_left)} days → ${r.status}` },
			},
		},
		"Labour Productivity": {
			row: (r) => `${r.shed} ${r.customer || ""}`,
			cols: {
				n: { f: "Count of submitted Site Daily Reports for the shed", calc: (r) => cnt(r.n, "report") },
				md: { f: "Σ crew rows ticked Present across those reports", calc: (r) => `${n(r.md)} man-days over ${cnt(r.n, "report")}` },
				area: { f: "Σ Area Done Today on all submitted Site Daily Reports of the shed", calc: (r) => `${n(r.area)} sq ft` },
				prod: { f: "Area Done / Man-days (1 decimal)", calc: (r) => (flt(r.md) ? `${n(r.area)} / ${n(r.md)} = ${n(r.prod, 1)}` : "no man-days → 0") },
				cost: { f: "Σ debit to Site Labour Cost accounts on submitted Journal Entries tagged with the shed", calc: (r) => c(r.cost) },
				cpsf: { f: "Labour Cost / Area Done", calc: (r) => (flt(r.area) ? `${c(r.cost)} / ${n(r.area)} = ${c(r.cpsf, 2)}` : "no area done → 0") },
			},
		},
		"Maintenance Cost Trend": {
			row: (r) => r.month,
			cols: {
				rep: { f: "Σ (labour cost + material cost) of Shed Repairs with repair date in the month", calc: (r) => c(r.rep) },
				upk: { f: "Σ cost of Material Upkeep Entries with entry date in the month", calc: (r) => c(r.upk) },
				tot: { f: "Repairs + Upkeep", calc: (r) => `${c(r.rep)} + ${c(r.upk)} = ${c(r.tot)}` },
				rev: { f: "Σ net total of submitted non-return Sales Invoices posted in the month", calc: (r) => c(r.rev) },
				pct: { f: "Total Maintenance / Rent Billed x 100", calc: (r) => (flt(r.rev) ? `${c(r.tot)} / ${c(r.rev)} x 100 = ${pc(r.pct)}` : "nothing billed → 0%") },
			},
		},
		"Monthly Profit Trend": {
			row: (r) => r.month,
			cols: {
				rev: { f: "Σ net total of submitted non-return Sales Invoices posted in the month", calc: (r) => c(r.rev) },
				col: { f: "Σ paid amount of submitted Receive Payment Entries posted in the month", calc: (r) => c(r.col) },
				pur: { f: "Σ net total of submitted Purchase Invoices posted in the month", calc: (r) => c(r.pur) },
				lab: { f: "Σ debit to Site Labour Cost accounts on submitted Journal Entries posted in the month", calc: (r) => c(r.lab) },
				margin: { f: "Rent Billed - Vendor Bills - Site Labour", calc: (r) => `${c(r.rev)} - ${c(r.pur)} - ${c(r.lab)} = ${c(r.margin)}` },
				mp: { f: "Operating Margin / Rent Billed x 100", calc: (r) => (flt(r.rev) ? `${c(r.margin)} / ${c(r.rev)} x 100 = ${pc(r.mp)}` : "nothing billed → 0%") },
			},
		},
		"Order Book and Backlog": {
			row: (r) => r.month,
			cols: {
				n: { f: "Count of Live / Extension sheds with Start Date ≤ month end and End Date ≥ month start", calc: (r) => cnt(r.n, "shed") },
				area: { f: "Σ Area (sq ft) of the sheds running in the month", calc: (r) => `${n(r.area)} sq ft over ${cnt(r.n, "shed")}` },
				rent: { f: "Σ (area x monthly rate psf) of the sheds running in the month (full month, not pro-rated)", calc: (r) => `${c(r.rent)} = ${n(r.area)} sq ft at an average ${c(flt(r.area) ? r.rent / r.area : 0, 2)} psf` },
				ending: { f: "Count of Live / Extension sheds whose End Date falls in the month", calc: (r) => cnt(r.ending, "shed") + " ending" },
				risk: { f: "Σ (area x monthly rate psf) of the sheds ending in the month", calc: (r) => `${cnt(r.ending, "shed")} → ${c(r.risk)}` },
				cum: { f: "Cumulative of the previous months + Contracted Rent of this month", calc: (r) => `${c(r.cum - r.rent)} + ${c(r.rent)} = ${c(r.cum)}` },
			},
		},
		"PO Consumption": {
			row: (r) => `${r.name} · ${r.item}`,
			cols: {
				billed: { f: "Billed Amount on the order line / Rate", calc: (r) => (flt(r.rate) ? `${c(r.billed_amt)} / ${c(r.rate, 2)} = ${n(r.billed, 2)}` : "no rate → 0") },
				balance: { f: "PO Qty - Billed Qty", calc: (r) => `${n(r.qty, 2)} - ${n(r.billed, 2)} = ${n(r.balance, 2)}` },
				pct: { f: "Billed Qty / PO Qty x 100", calc: (r) => (flt(r.qty) ? `${n(r.billed, 2)} / ${n(r.qty, 2)} x 100 = ${pc(r.pct)}` : "no PO qty → 0%") },
				days: { f: "PO Valid Till (contract end) - today (999 if no contract end)", calc: (r) => (r.end ? `${d(r.end)} - today = ${n(r.days)} days` : "no contract end → 999") },
				alert: { f: "% Consumed ≥ alert level 2 → Critical; ≥ alert level 1 → Warning; else 0-30 Days Left → Expiring (levels from Shivji Valji Settings)", calc: (r) => `${pc(r.pct)} vs ${pc(r.a1, 0)} / ${pc(r.a2, 0)}, ${n(r.days)} days left → ${r.alert || "no alert"}` },
			},
		},
	});
})();
