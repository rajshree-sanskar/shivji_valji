// Column-level calculation logic (the orange (i) on report headers) for reports B.
// Registered with window.sv_register_cols (see shivji.v7.js); merged per column into window.SV_COLS.
(function () {
	const n = sv_n, c = sv_c, pc = sv_pc;
	const d = (v) => sv_d(v);
	const cnt = (v, what) => `${n(v)} ${what}`;

	// Project Lifecycle Funnel: what each stage counts
	const STAGE_SRC = {
		1: "Leads (all)",
		2: "submitted Quotations",
		3: "submitted Sales Orders",
		4: "submitted Sales Orders at PO stage Final PO / Mutually Approved / Amended",
		5: "Handover Packs with sign-off done",
		6: "Sheds with status Live or Extension",
		7: "Dismantling Plans with status Planned / In Progress / Material Returned",
		8: "Sheds with status Closed",
	};
	const stage_no = (r) => parseInt(String(r.stage || "0"), 10);

	window.sv_register_cols({
		// ------------------------------------------------------------------ new reports
		"Portfolio Analysis": {
			row: (r) => r.grp,
			cols: {
				n: { f: "Count of Sheds in the group (all statuses)", calc: (r) => cnt(r.n, "sheds") },
				area: { f: "Σ Area (sq ft) of the group's sheds", calc: (r) => `${n(r.area)} sq ft over ${n(r.n)} sheds` },
				rev: { f: "Σ Monthly Revenue (Area x Rate psf/mo, stored on each Shed) of the group's sheds, all statuses", calc: (r) => `${c(r.rev)} from ${n(r.n)} sheds` },
				m: { f: "Simple (unweighted) average of each shed's Margin % ((Revenue to date - Cost to date) / Revenue to date x 100)", calc: (r) => `Σ shed margin % / ${n(r.n)} sheds = ${pc(r.m)}` },
				share: { f: "Monthly Revenue / Σ Monthly Revenue of all groups x 100", calc: (r) => `${c(r.rev)} / ${c(r.tot)} x 100 = ${pc(r.share)}` },
			},
		},
		"PO Stage Ageing": {
			row: (r) => `${r.name} ${r.customer || ""}`,
			cols: {
				age: { f: "Today - In Stage Since (date of the last PO stage change, else the order date)", calc: (r) => `today - ${d(r.since)} = ${n(r.age)} days` },
				total_age: { f: "Today - Customer PO Date (else the order date)", calc: (r) => `today - ${d(r.po_from)} = ${n(r.total_age)} days` },
			},
		},
		"Price History": {
			row: (r) => `${r.doc} · ${r.item}`,
			cols: {
				months: {
					f: "Final PO: (Contract End - Contract Start) days / 30, rounded down, minimum 1 (1 if no contract end). Quote: 0 (not computed)",
					calc: (r) => (r.doc_type === "Quotation" ? "quote → 0" : r.c_to ? `(${d(r.c_to)} - ${d(r.c_from)}) / 30 → ${n(r.months)} months` : "no contract end date → 1 month"),
				},
				area: {
					f: "Final PO: Order line Qty / Duration (months). Quote: 0 (not computed)",
					calc: (r) => (r.doc_type === "Quotation" ? "quote → 0" : `${n(r.qty, 2)} / ${n(r.months)} = ${n(r.area, 2)} sq ft`),
				},
			},
		},
		"Price Realisation": {
			row: (r) => `${r.so} ${r.customer || ""}`,
			cols: {
				realisation_pct: {
					f: "Final PO Rate (first item of the Sales Order) / First Quote Rate (rate on the original quotation at the start of its amendment chain) x 100, 1 decimal",
					calc: (r) => (r.first_rate ? `${c(r.final_rate, 2)} / ${c(r.first_rate, 2)} x 100 = ${pc(r.realisation_pct)}` : "no linked quotation → not computed"),
				},
			},
		},
		"Project Lifecycle Funnel": {
			row: (r) => r.stage,
			cols: {
				n: {
					f: "Count per stage: 1 Leads; 2 submitted Quotations; 3 submitted Sales Orders; 4 submitted Sales Orders at PO stage Final PO / Mutually Approved / Amended; 5 Handover Packs signed off; 6 Sheds Live or Extension; 7 Dismantling Plans Planned / In Progress / Material Returned; 8 Sheds Closed",
					calc: (r) => `count of ${STAGE_SRC[stage_no(r)] || "records"} = ${n(r.n)}`,
				},
				conv: {
					f: "Count / Count of the previous stage x 100 (previous stage = last stage above with a non-zero count; first stage = 100%)",
					calc: (r) => (r.prev ? `${n(r.n)} / ${n(r.prev)} x 100 = ${pc(r.conv)}` : "first stage → 100%"),
				},
				val: {
					f: "Stage 2: Σ grand total (incl. tax) of submitted Quotations; stages 3 and 4: Σ grand total of those Sales Orders; other stages are not valued (0)",
					calc: (r) => ([2, 3, 4].includes(stage_no(r)) ? `Σ grand total of ${STAGE_SRC[stage_no(r)]} = ${c(r.val)}` : "not valued → 0"),
				},
			},
		},
		"Quote Funnel by Industry": {
			row: (r) => r.industry,
			cols: {
				q: { f: "Count of submitted Quotations whose party is a client of this industry (no client industry, or quote to a Lead → Other)", calc: (r) => cnt(r.q, "quotes") },
				val: { f: "Σ grand total (incl. tax, company currency) of those Quotations", calc: (r) => `${c(r.val)} over ${n(r.q)} quotes` },
				won: { f: "Count of those Quotations with status Ordered", calc: (r) => cnt(r.won, "won") },
				lost: { f: "Count of those Quotations with status Lost", calc: (r) => cnt(r.lost, "lost") },
				open: { f: "Count of those Quotations with status Open or Partially Ordered", calc: (r) => cnt(r.open, "open") },
				wr: { f: "Won / (Won + Lost) x 100 (open quotes excluded)", calc: (r) => (flt(r.won) + flt(r.lost) ? `${n(r.won)} / (${n(r.won)} + ${n(r.lost)}) x 100 = ${pc(r.wr)}` : "no decided quotes → 0") },
				avg: { f: "Quoted Value / Quotes", calc: (r) => `${c(r.val)} / ${n(r.q)} = ${c(r.avg)}` },
			},
		},
		"Receivables Ageing by Group": {
			row: (r) => `${r.name} ${r.customer || ""}`,
			cols: {
				days: { f: "Today - Due Date (0 if not yet due)", calc: (r) => `today - ${d(r.due)} = ${n(r.raw_days)} → ${n(r.days)} days` },
				bucket: { f: "Today - Due Date: ≤ 0 Not due; 1-30 → 0-30; 31-60; 61-90; above 90 → 90+", calc: (r) => `${n(r.raw_days)} days → ${r.bucket}` },
				interest: {
					f: "Outstanding x Interest rate % / 100 x Days Overdue / 365 (rate = client's interest rate; else the late-interest % in Shivji Valji Settings if the client has a contract reference; else 0)",
					calc: (r) => `${c(r.out, 2)} x ${n(r.rate, 2)}% x ${n(r.days)} / 365 = ${c(r.interest, 2)}`,
				},
			},
		},
		"Renewal Metrics": {
			row: (r) => r.metric,
			cols: {
				value: {
					f: "Renewal rate = (Extend + Rollover) decisions / all decisions (Extend + Rollover + Dismantle) on submitted Shed Extensions x 100; Revenue at risk = Σ Monthly Revenue of Live / Extension sheds with ≤ 60 days to end; Annualised = monthly at risk x 12; other rows are counts",
					calc: (r) => {
						const m = r.metric || "";
						if (m.startsWith("Live / extended")) return `count of Sheds with status Live or Extension = ${r.value}`;
						if (m.startsWith("Renewal rate")) return flt(r.ext) + flt(r.dis) ? `${n(r.ext)} / (${n(r.ext)} + ${n(r.dis)}) x 100 = ${r.value}` : "no decisions yet → n/a";
						if (m.includes("(extend / rollover)")) return `count of submitted Shed Extensions with decision Extend or Rollover (new PO) = ${r.value}`;
						if (m.includes("(dismantle)")) return `count of submitted Shed Extensions with decision Dismantle = ${r.value}`;
						if (m.startsWith("Overdue")) return `count of Live / Extension sheds with Days to End ≤ 30 and no decision recorded = ${r.value}`;
						if (m.startsWith("Monthly revenue")) return `Σ Monthly Revenue of Live / Extension sheds with Days to End ≤ 60 (incl. already past end) = ${c(r.risk)}`;
						if (m.startsWith("Annualised")) return `${c(r.risk)} x 12 = ${c(flt(r.risk) * 12)}`;
						return String(r.value);
					},
				},
			},
		},
		"Repeat Business Benchmark": {
			row: (r) => `${r.customer} · ${r.product} · ${r.yr}`,
			cols: {
				rate: { f: "Simple average of Rate psf/mo of the client's sheds at this plant for this product, started in the year", calc: (r) => `Σ rates / ${n(r.sheds)} sheds = ${c(r.rate, 2)}` },
				m: { f: "Simple average of Margin % of those sheds", calc: (r) => `Σ margin % / ${n(r.sheds)} sheds = ${pc(r.m)}` },
				cost: {
					f: "Average Actual Cost psf/mo of all Costing Benchmarks (written by Shed Closure Reviews: actual cost / (area x months live)) for the same plant and product (any client, any year)",
					calc: (r) => (flt(r.cost) ? `average of benchmarks = ${c(r.cost, 2)}` : "no benchmark for this plant + product → 0"),
				},
				yoy: {
					f: "(Avg Rate this year - Avg Rate of the previous year on record for the same client, plant and product) / previous x 100; 0 for the first year",
					calc: (r) => (flt(r.prev_rate) ? `(${c(r.rate, 2)} - ${c(r.prev_rate, 2)}) / ${c(r.prev_rate, 2)} x 100 = ${pc(r.yoy)}` : "first year on record → 0"),
				},
			},
		},
		"Repeat Failure Analysis": {
			row: (r) => r.val,
			cols: {
				n: { f: "Count of Shed Repair entries in the group (by the chosen dimension)", calc: (r) => `${n(r.n)} repairs on ${n(r.sheds)} sheds` },
				cost: { f: "Σ (Labour Cost + Material Cost) of those repairs", calc: (r) => `${c(r.cost)} over ${n(r.n)} repairs` },
				bill: { f: "Count of those repairs marked Billable", calc: (r) => `${n(r.bill)} of ${n(r.n)} repairs` },
				per: { f: "Repairs / number of distinct sheds that had a repair in the group", calc: (r) => `${n(r.n)} / ${n(r.sheds)} = ${n(r.per, 2)}` },
			},
		},
		"Revenue Concentration": {
			row: (r) => `${r.rank}. ${r.customer}`,
			cols: {
				rank: { f: "Position when clients are sorted by Revenue Billed, highest first", calc: (r) => `#${r.rank} by ${c(r.rev)}` },
				rev: { f: "Σ net total (before tax, company currency) of the client's submitted, non-return Sales Invoices (all time)", calc: (r) => c(r.rev) },
				share: { f: "Revenue Billed / Σ Revenue Billed of all clients x 100", calc: (r) => `${c(r.rev)} / ${c(r.tot)} x 100 = ${pc(r.share)}` },
				cum: { f: "Running total of Share % from rank 1 down to this client", calc: (r) => `${pc(r.cum - r.share)} + ${pc(r.share)} = ${pc(r.cum)}` },
				flag: { f: "Share > 15% → Concentration risk; else rank ≤ 10 → Top-10 account; else blank", calc: (r) => `${pc(r.share)}, rank ${r.rank} → ${r.flag || "(none)"}` },
			},
		},
		"Revenue Mix and Value-added Services": {
			row: (r) => r.month,
			cols: {
				rent: { f: "Σ net total of submitted, non-return Sales Invoices posted in the month with Charge Type Rent or blank", calc: (r) => c(r.rent) },
				mob: { f: "Σ net total of submitted, non-return Sales Invoices posted in the month with Charge Type Mob/Demob or Advance", calc: (r) => c(r.mob) },
				trn: { f: "Σ net total of submitted, non-return Sales Invoices posted in the month with Charge Type Transport", calc: (r) => c(r.trn) },
				oth: { f: "Σ net total of submitted, non-return Sales Invoices posted in the month with Charge Type Repair or One-time Charge", calc: (r) => c(r.oth) },
				tot: { f: "Rent + Mobilisation / Demob + Transport + Repairs & Extras", calc: (r) => `${c(r.rent)} + ${c(r.mob)} + ${c(r.trn)} + ${c(r.oth)} = ${c(r.tot)}` },
				vas: { f: "(Total - Rent) / Total x 100", calc: (r) => (flt(r.tot) ? `(${c(r.tot)} - ${c(r.rent)}) / ${c(r.tot)} x 100 = ${pc(r.vas)}` : "no billing → 0") },
			},
		},
		"Safety and Site Quality Scorecard": {
			row: (r) => `${r.shed} ${r.customer || ""}`,
			cols: {
				open: { f: "Count of the shed's Site Issues with status other than Closed", calc: (r) => cnt(r.open, "open issues") },
				crit: { f: "Count of the shed's open Site Issues with severity Critical", calc: (r) => cnt(r.crit, "critical") },
				checks: { f: "Count of Site Checklist result lines for the shed with result OK or Not OK", calc: (r) => `${n(r.checks)} checks (${n(r.not_ok)} Not OK)` },
				fail: { f: "Not OK results / Checks Done x 100", calc: (r) => (r.checks ? `${n(r.not_ok)} / ${n(r.checks)} x 100 = ${pc(r.fail)}` : "no checks → 0") },
				visits: { f: "Count of Site Visit Logs for the shed with check-in in the last 30 days", calc: (r) => cnt(r.visits, "visits") },
				score: {
					f: "100 - 15 x Critical - 5 x (Open Issues - Critical) - 0.8 x Not-OK Rate % + min(Site Visits, 5); whole number (truncated), kept between 0 and 100",
					calc: (r) => {
						const raw = 100 - 15 * flt(r.crit) - 5 * (flt(r.open) - flt(r.crit)) - 0.8 * flt(r.fail) + Math.min(flt(r.visits), 5);
						return `100 - 15 x ${n(r.crit)} - 5 x ${n(flt(r.open) - flt(r.crit))} - 0.8 x ${n(r.fail, 1)} + ${n(Math.min(flt(r.visits), 5))} = ${n(raw, 1)} → ${n(r.score)}`;
					},
				},
				rating: { f: "Score ≥ 80 Safe; 60-79 Needs attention; below 60 High risk", calc: (r) => `${n(r.score)} → ${r.rating}` },
			},
		},
		"Seasonal Demand": {
			row: (r) => `${r.month} (${r.season})`,
			cols: {
				leads: { f: "Count of Leads created in the month", calc: (r) => cnt(r.leads, "enquiries") },
				quotes: { f: "Count of submitted Quotations dated in the month", calc: (r) => cnt(r.quotes, "quotes") },
				area: { f: "Σ item Qty on submitted Sales Orders dated in the month (divided by the order's months only if Sales Order has a Months field, which it currently does not)", calc: (r) => `${n(r.area, 2)} sq ft` },
				val: { f: "Σ grand total (incl. tax) of submitted Sales Orders dated in the month, added once per item line of each order", calc: (r) => c(r.val) },
				idx: { f: "Enquiries in the month / average monthly Enquiries over the 12 months shown, 2 decimals", calc: (r) => `${n(r.leads)} / ${n(r.avg, 2)} = ${n(r.idx, 2)}` },
			},
		},
		"Shed Contract Expiry": {
			row: (r) => `${r.name} ${r.customer || ""}`,
			cols: {
				days_left: { f: "End Date - Today (negative = already past end date)", calc: (r) => `${d(r.end_date)} - today = ${n(r.days_left)} days` },
				band: { f: "Days Left < 0 Overdue; 0-15 → 0-15 days; 16-30 → 16-30 days; 31-60 → 31-60 days; above 60 → 60+ days", calc: (r) => `${n(r.days_left)} days → ${r.band}` },
				monthly_revenue: {
					f: "Shed Monthly Revenue = Area (sq ft) x Rate psf/mo (stored on the Shed)",
					calc: (r) => (flt(r.area_sqft) ? `${n(r.area_sqft)} sq ft x ${c(flt(r.monthly_revenue) / flt(r.area_sqft), 2)} = ${c(r.monthly_revenue)}` : c(r.monthly_revenue)),
				},
			},
		},
		"Spend Analysis": {
			row: (r) => r.grp,
			cols: {
				amt: { f: "Σ net amount (before tax, company currency) of the group's item lines on submitted Purchase Invoices (group = item group / invoice's shed, else Head office / supplier)", calc: (r) => `${c(r.amt)} over ${n(r.n)} bills` },
				n: { f: "Count of distinct submitted Purchase Invoices with at least one line in the group", calc: (r) => cnt(r.n, "bills") },
				pct: { f: "Spend / Σ Spend of all groups x 100", calc: (r) => `${c(r.amt)} / ${c(r.tot)} x 100 = ${pc(r.pct)}` },
			},
		},
		"Statutory Compliance Tracker": {
			row: (r) => r.customer,
			cols: {
				n: { f: "Count of Compliance Calendar Items for the client", calc: (r) => cnt(r.n, "items") },
				ok: { f: "Count of those items with status Accepted", calc: (r) => `${n(r.ok)} of ${n(r.n)}` },
				pend: { f: "Count of those items with status Pending, Prepared, Checked or Submitted", calc: (r) => `${n(r.pend)} of ${n(r.n)}` },
				rej: { f: "Count of those items with status Rejected", calc: (r) => `${n(r.rej)} of ${n(r.n)}` },
				late: { f: "Count of those items not Accepted / Submitted whose Due Date is before today", calc: (r) => `${n(r.late)} of ${n(r.n)}` },
				acc: { f: "Accepted / Items x 100", calc: (r) => `${n(r.ok)} / ${n(r.n)} x 100 = ${pc(r.acc)}` },
				risk: { f: "Rejected > 0 or Overdue > 1 → High - penalties / gate-pass risk; Overdue = 1 → Medium; else Low", calc: (r) => `Rejected ${n(r.rej)}, Overdue ${n(r.late)} → ${r.risk}` },
			},
		},
		"Transport Rate History": {
			row: (r) => `${r.route} (${r.vt || "-"})`,
			cols: {
				n: { f: "Count of Transport Trips on the route and vehicle type that have a selected rate (any status)", calc: (r) => cnt(r.n, "trips") },
				avg: { f: "Σ selected rate / Trips", calc: (r) => `${c(flt(r.avg) * flt(r.n))} / ${n(r.n)} = ${c(r.avg)}` },
				mn: { f: "Lowest selected rate among those trips", calc: (r) => `min of ${n(r.n)} rates = ${c(r.mn)}` },
				mx: { f: "Highest selected rate among those trips", calc: (r) => `max of ${n(r.n)} rates = ${c(r.mx)}` },
				best: { f: "Selected transporter with the lowest average selected rate on the route and vehicle type", calc: (r) => `${r.best || "-"}: average ${c(r.best_avg)} over ${n(r.best_n)} trips` },
			},
		},
		"Upkeep Cost by Material": {
			row: (r) => `${r.item} · ${r.typ}`,
			cols: {
				cycles: { f: "Count of distinct sheds on the item's Material Upkeep Entries of this type (entries without a shed count together as one)", calc: (r) => cnt(r.cycles, "cycles") },
				cost: { f: "Σ Cost of those Material Upkeep Entries", calc: (r) => c(r.cost) },
				per: { f: "Total Cost / Cycles", calc: (r) => `${c(r.cost)} / ${n(r.cycles || 1)} = ${c(r.per)}` },
			},
		},
		"Vendor Performance": {
			row: (r) => r.supplier,
			cols: {
				n: { f: "Count of the vendor's submitted Purchase Invoices", calc: (r) => cnt(r.n, "bills") },
				spend: { f: "Σ net total (before tax, company currency) of those Purchase Invoices", calc: (r) => `${c(r.spend)} over ${n(r.n)} bills` },
				avg: { f: "Spend / Bills", calc: (r) => `${c(r.spend)} / ${n(r.n)} = ${c(r.avg)}` },
				out: { f: "Σ outstanding amount (incl. tax) of those Purchase Invoices", calc: (r) => c(r.out) },
				dpo: { f: "Average of (Payment Entry date - Purchase Invoice date) over every submitted payment allocated to the vendor's invoices, whole days (truncated)", calc: (r) => (r.dpo ? `${n(r.dpo)} days` : "no payments yet → 0") },
				share: { f: "Spend / Σ Spend of all vendors x 100", calc: (r) => `${c(r.spend)} / ${c(r.tot)} x 100 = ${pc(r.share)}` },
				note: {
					f: "Share > 40% → Single-vendor dependence; else Outstanding > 50% of Spend → Overdue payables; else Healthy",
					calc: (r) => `share ${pc(r.share)}; outstanding ${c(r.out)} vs 50% of spend ${c(flt(r.spend) * 0.5)} → ${r.note}`,
				},
			},
		},
		"Warehouse Output": {
			row: (r) => `${r.who} · ${r.act}`,
			cols: {
				jobs: { f: "Count of Warehouse Work Logs for the worker (else team) and activity", calc: (r) => cnt(r.jobs, "logs") },
				qty: { f: "Σ Qty on those logs", calc: (r) => `${n(r.qty, 2)} over ${n(r.jobs)} logs` },
				ta: { f: "Average Turnaround (days) over those logs; each log's turnaround = Ready for Dispatch On - Returned On", calc: (r) => `average over ${n(r.jobs)} logs = ${n(r.ta, 2)} days` },
			},
		},
		"Win Loss Analysis": {
			row: (r) => r.val,
			cols: {
				won: { f: "Count of submitted Quotations in the group with status Ordered", calc: (r) => cnt(r.won, "won") },
				lost: { f: "Count of submitted Quotations in the group with status Lost", calc: (r) => cnt(r.lost, "lost") },
				open: { f: "Count of submitted Quotations in the group with any other status (Open, Partially Ordered, Expired ...)", calc: (r) => cnt(r.open, "open") },
				rate: { f: "Won / (Won + Lost) x 100 (open quotes excluded)", calc: (r) => (flt(r.won) + flt(r.lost) ? `${n(r.won)} / (${n(r.won)} + ${n(r.lost)}) x 100 = ${pc(r.rate)}` : "no decided quotes → 0") },
				won_value: { f: "Σ grand total (incl. tax, quotation currency) of the group's won (Ordered) Quotations", calc: (r) => `${c(r.won_value)} over ${n(r.won)} won quotes` },
			},
		},
		"Worker File Status": {
			row: (r) => `${r.name} ${r.en || ""}`,
			cols: {
				ok: {
					f: "Complete when ID, Bank details (bank + account no.), PF (UAN), ESIC and Photo are filled and the Medical, Insurance and Training expiry dates are set and not past (checked when the Employee is saved)",
					calc: (r) => (r.ok ? "no gaps → complete" : `gaps: ${r.gaps || "-"} → incomplete`),
				},
				dep: { f: "File Complete → Yes; otherwise BLOCKED", calc: (r) => `${r.ok ? "complete" : "incomplete"} → ${r.dep}` },
			},
		},

		// ------------------------------------------------------------------ additions / corrections to specs in shivji.v7.js
		"Fleet Utilisation": {
			cols: {
				deployed: { f: "Σ stock-ledger qty of the item in Site warehouses up to the To Date (end of period)", calc: (r) => `${n(r.deployed)} at client sites` },
				idle: { f: "Σ stock-ledger qty of the item in Yard / Stores warehouses up to the To Date", calc: (r) => `${n(r.idle)} in yard` },
				jw: { f: "Σ stock-ledger qty of the item in Job Work warehouses up to the To Date", calc: (r) => `${n(r.jw)} with job workers` },
				repairs: { f: "Count of the item's Material Upkeep Entries of type Repair or Refurbishment (all time)", calc: (r) => cnt(r.repairs, "repairs") },
			},
		},
		"Rental Yield by Product": {
			cols: {
				n: { f: "Count of the product's sheds with status Live or Extension", calc: (r) => cnt(r.n, "live sheds") },
				area: { f: "Σ Area (sq ft) of the product's Live / Extension sheds", calc: (r) => `${n(r.area)} sq ft over ${n(r.n)} sheds` },
				rate: { f: "Σ (Area x Rate psf/mo) / Σ Area, over the product's Live, Extension and Closed sheds", calc: (r) => `area-weighted average = ${c(r.rate, 2)} per sq ft per month` },
				real: { f: "Contract Rate / List Rate x 100", calc: (r) => (flt(r.list) ? `${c(r.rate, 2)} / ${c(r.list, 2)} x 100 = ${pc(r.real)}` : "no list rate → 0") },
				yld: { f: "Revenue Billed / Sq ft-months Rented", calc: (r) => (flt(r.sqm) ? `${c(r.rev)} / ${n(r.sqm)} = ${c(r.yld, 2)} per sq ft per month` : "nothing rented yet → 0") },
				sqm: { f: "Σ Area x months on rent over Live, Extension and Closed sheds (days from Start Date to the earlier of End Date and today, / 30)", calc: (r) => `${n(r.sqm)} sq ft-months` },
				rev: { f: "Σ Revenue to Date of the product's Live, Extension and Closed sheds", calc: (r) => c(r.rev) },
				cost: { f: "Σ Cost to Date of the product's Live, Extension and Closed sheds", calc: (r) => c(r.cost) },
			},
		},
		"Material Utilisation": {
			cols: {
				total: { f: "Σ actual qty of the item in all warehouses (incl. Goods In Transit, Job Work and Scrap and Loss)", calc: (r) => `${n(r.total)} in all warehouses` },
				deployed: { f: "Σ actual qty of the item in Site warehouses", calc: (r) => `${n(r.deployed)} at client sites` },
				yard: { f: "Σ actual qty of the item in Yard / Stores warehouses", calc: (r) => `${n(r.yard)} in yard` },
				other: { f: "Total Qty - At Client Sites - In Yard (transit, job work and scrap & loss)", calc: (r) => `${n(r.total)} - ${n(r.deployed)} - ${n(r.yard)} = ${n(r.other)}` },
			},
		},
		"Collection Efficiency and DSO": {
			cols: {
				billed: { f: "Σ net total (before tax) of the client's submitted, non-return Sales Invoices posted in the last 365 days", calc: (r) => c(r.billed) },
				paid: { f: "Σ over those invoices of (Net Total - Outstanding x Net Total / Grand Total), i.e. billed less the pre-tax share still outstanding", calc: (r) => `${c(r.billed)} - ${c(flt(r.billed) - flt(r.paid))} = ${c(r.paid)}` },
				out: { f: "Σ outstanding amount (incl. tax) of those invoices", calc: (r) => c(r.out) },
				dso: { f: "Outstanding / Billed (12m) x 365, rounded down", calc: (r) => `${c(r.out)} / ${c(r.billed)} x 365 = ${n(flt(r.out) / flt(r.billed) * 365, 1)} → ${n(r.dso)} days` },
				oldest: { f: "Largest (today - Due Date) among those invoices that still have an outstanding amount, minimum 0", calc: (r) => `${n(r.oldest)} days` },
			},
		},
		"Income to Maintenance Ratio": {
			cols: {
				rev: { f: "Shed Revenue to Date (Σ net total of submitted Sales Invoices for the shed, else income booked on its cost centre)", calc: (r) => c(r.rev) },
				rep: { f: "Σ (Labour Cost + Material Cost) of the shed's Repair rows", calc: (r) => c(r.rep) },
				upk: { f: "Σ Cost of Material Upkeep Entries tagged to the shed", calc: (r) => c(r.upk) },
				verdict: {
					f: "Ratio (unrounded) > 10x Excellent; > 5x up to 10x Healthy; ≤ 5x Watch - high upkeep; no maintenance cost → No maintenance logged",
					calc: (r) => (flt(r.maint) ? `${n(r.ratio, 1)}x → ${r.verdict}` : `no maintenance cost → ${r.verdict}`),
				},
			},
		},
		"Shed Profitability": {
			cols: {
				revenue: { f: "Σ net total of submitted Sales Invoices tagged to the shed; if none, net Income (credit - debit) booked on the shed's cost centre", calc: (r) => c(r.revenue) },
				cost: { f: "Σ (debit - credit) of GL Entries on Expense accounts on the shed's cost centre", calc: (r) => c(r.cost) },
				budget: { f: "Σ Budget Amount of the Budgets on the shed's cost centre (draft or submitted, not cancelled)", calc: (r) => (flt(r.budget) ? c(r.budget) : "no budget → 0") },
				overrun: { f: "Budget set and Cost > Budget → OVERRUN", calc: (r) => (flt(r.budget) ? `${c(r.cost)} vs ${c(r.budget)} → ${r.overrun || "within budget"}` : "no budget set") },
			},
		},
		"Estimated vs Actual Cost": {
			cols: {
				actual_qty: { f: "By cost head: Labour = Σ headcount on Site Daily Reports; Transport = count of trips; Material = consumables issued to the site warehouse; Equipment Hire = hire bills; Site Expenses = expense claims", calc: (r) => `${n(r.actual_qty, 2)} ${r.uom || ""} (${r.source || "-"})` },
				actual: { f: "Σ (debit - credit) of GL Entries on the shed's cost centre in accounts of the cost head's category (Transport: else Σ agreed trip rates; Site Expenses: + sanctioned expense claims)", calc: (r) => `${c(r.actual)} (${r.source || "-"})` },
			},
		},
	});
})();
