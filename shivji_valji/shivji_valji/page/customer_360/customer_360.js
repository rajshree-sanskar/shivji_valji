frappe.pages["customer-360"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: "Customer 360", single_column: true });
	const $body = $('<div class="c360 p-3"></div>').appendTo(page.main);
	const fmt = (v) => "₹ " + Math.round(v || 0).toLocaleString("en-IN");
	const f = {
		group: page.add_field({ fieldname: "group", label: "Client Group", fieldtype: "Link", options: "Customer", change: () => load() }),
		customer: page.add_field({ fieldname: "customer", label: "Client", fieldtype: "Link", options: "Customer", change: () => load() }),
		plant: page.add_field({ fieldname: "plant", label: "Plant", fieldtype: "Link", options: "Client Plant", get_query: () => ({ filters: f.customer.get_value() ? { customer: f.customer.get_value() } : {} }), change: () => load() }),
	};
	const card = (title, inner, cls = "") => !inner ? "" : `<div class="c3-card ${cls}"><div class="c3-head">${title}</div><div class="c3-body">${inner}</div></div>`;
	const money = (v) => (v ? fmt(v) : "-");
	const PILL = { good: ["#e6f4ea", "#1e7a3c"], warn: ["#fff1dc", "#9a5b00"], bad: ["#fde8e6", "#b42318"], gray: ["#f1f1f1", "#4b5563"] };
	const pill = (t, k = "gray") => t ? `<span class="c3-pill" style="background:${PILL[k][0]};color:${PILL[k][1]}">${t}</span>` : "";
	const kind = (t) => /^(live|mutually approved|paid|accepted|kept|complete|signed|final po|closed)/i.test(t) ? "good" : /^(overdue|broken|rejected|returned|critical|high)/i.test(t) ? "bad" : /^(pending|open|extension|amended|draft|in progress|planned|rescheduled)/i.test(t) ? "warn" : "gray";
	const sp = (t) => pill(t, kind(t || ""));
	const daysPill = (d) => d == null ? "" : pill(d + " d", d <= 30 ? "bad" : d <= 60 ? "warn" : "good");
	const bar = (p) => `<span class="c3-bar"><i style="width:${Math.min(100, Math.max(0, p || 0))}%"></i></span> ${(p || 0).toFixed(0)}%`;
	const tbl = (head, rows) => rows.length ? `<table class="table"><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${c ?? ""}</td>`).join("")}</tr>`).join("")}</tbody></table>` : "";
	const link = (dt, n) => `<a href="/desk/${frappe.router.slug(dt)}/${n}">${n}</a>`;
	const tile = (label, value, sub = "") => `<div class="c3-tile"><span>${label}</span><b>${value}</b><small>${sub}</small></div>`;
	const hbars = (items, color = "#f7931e") => { const mx = Math.max(...items.map((i) => i.value), 1); return `<div class="c3-hb">${items.map((i) => `<div class="c3-hr"><span class="c3-hl" title="${i.label}">${i.label}</span><span class="c3-ht"><i style="width:${Math.max(2, i.value / mx * 100)}%;background:${i.color || color}"></i></span><b>${i.text}</b></div>`).join("")}</div>`; };
	const donut = (parts, centre, sub) => { let a = 0; const tot = parts.reduce((x, p) => x + p.v, 0) || 1; const stops = parts.filter((p) => p.v).map((p) => { const s0 = a; a += p.v / tot * 100; return `${p.c} ${s0}% ${a}%`; }).join(","); return `<div class="c3-donut" style="background:conic-gradient(${stops || "#e5e7eb 0 100%"})"><div><b>${centre}</b><small>${sub}</small></div></div>`; };
	const gantt = (g, bills, multi) => {
		g = (g || []).filter((x) => x.start_date && x.end_date);
		if (!g.length) return "";
		const D = (x) => new Date(x).getTime(), DAY = 864e5, today = Date.now();
		let min = Math.min(...g.map((x) => D(x.start_date))), max = Math.max(...g.map((x) => D(x.end_date)));
		min = new Date(new Date(min).getFullYear(), new Date(min).getMonth(), 1).getTime(); const me = new Date(max); max = new Date(me.getFullYear(), me.getMonth() + 1, 1).getTime();
		const span = max - min, pct = (t) => ((t - min) / span * 100).toFixed(2);
		let months = "", c = new Date(min);
		while (c.getTime() < max) { const n = new Date(c.getFullYear(), c.getMonth() + 1, 1); months += `<div class="gt-m" style="left:${pct(c.getTime())}%;width:${((Math.min(n.getTime(), max) - c.getTime()) / span * 100).toFixed(2)}%">${c.toLocaleString("en", { month: "short" })}${c.getMonth() === 0 || c === min ? " " + String(c.getFullYear()).slice(2) : ""}</div>`; c = n; }
		const col = (x) => x.status === "Closed" ? "#9aa0a6" : x.days_to_end != null && x.days_to_end <= 30 ? "#c73a28" : x.days_to_end != null && x.days_to_end <= 60 ? "#f7931e" : "#27ae60";
		const rows = g.map((x) => {
			const s = D(x.start_date), e = D(x.end_date), done = Math.max(0, Math.min(1, (today - s) / (e - s))) * 100, k = col(x);
			const strip = (bills || []).filter((b) => b.custom_shed === x.name).map((b) => `<i class="gt-b ${b.outstanding_amount > 0 ? "due" : "paid"}" title="${b.name} ${b.custom_bill_from} to ${b.custom_bill_to} - ${b.outstanding_amount > 0 ? "Outstanding" : "Paid"}" style="left:${pct(D(b.custom_bill_from))}%;width:${Math.max(0.6, (D(b.custom_bill_to) - D(b.custom_bill_from)) / span * 100).toFixed(2)}%"></i>`).join("");
			return `<div class="gt-row"><div class="gt-lab"><a href="/desk/shed/${x.name}"><b>${x.name}</b></a><small>${multi ? (x.customer || "") : (x.shed_name || "")}</small></div><div class="gt-track">
				<div class="gt-bar" title="${x.name}: ${x.start_date} to ${x.end_date} | ${x.area_sqft} sq ft | ${x.status}" style="left:${pct(s)}%;width:${((e - s) / span * 100).toFixed(2)}%;background:${k}26;border:1px solid ${k}"><div class="gt-fill" style="width:${done.toFixed(0)}%;background:${k}"></div><span>${x.area_sqft || ""} sq ft &middot; ${x.status}</span></div>${strip}</div></div>`;
		}).join("");
		const tl = today >= min && today <= max ? `<div class="gt-today" style="left:${pct(today)}%"><span>Today</span></div>` : "";
		return `<div class="col-12 mb-3"><div class="card gt-card"><div class="card-header"><b>Contract timeline (Gantt)</b><span class="gt-leg"><i style="background:#27ae60"></i>Running <i style="background:#f7931e"></i>Ends &le; 60d <i style="background:#c73a28"></i>Ends &le; 30d <i style="background:#9aa0a6"></i>Closed <i class="paid"></i>Rent paid <i class="due"></i>Rent due</span></div>
			<div class="card-body gt"><div class="gt-head"><div class="gt-lab"></div><div class="gt-track gt-months">${months}</div></div><div class="gt-body">${rows}<div class="gt-overlay"><div class="gt-lab"></div><div class="gt-track">${tl}</div></div></div></div></div></div>`;
	};
	function load() {
		const group = f.group.get_value(), customer = f.customer.get_value();
		if (!group && !customer) return $body.html('<p class="text-muted">Choose a client group or a client (optionally a plant).</p>');
		frappe.call({ method: "shivji_valji.sales.customer_360", args: { customer, plant: f.plant.get_value(), group }, freeze: true }).then((r) => {
			const d = r.message, h = d.health || {};
			const ind = { Green: "green", Amber: "orange", Red: "red" }[h.custom_health] || "gray";
			const ag = d.ageing, sheds = d.sheds || [];
			const rent = sheds.reduce((a, x) => a + (x.monthly_revenue || 0), 0), out = (d.receivables || []).reduce((a, x) => a + (x.outstanding_amount || 0), 0);
			const nextExp = Math.min(...sheds.filter((x) => x.days_to_end != null).map((x) => x.days_to_end), 9999);
			const multi = !!d.group;
			const who = (x) => multi && x.customer ? `<br><small class="text-muted">${x.customer}</small>` : "";
			let html = `<div class="c3-top"><div><h4>${d.group || (d.customers || [])[0]}</h4>${multi ? `<div class="c3-sub">${(d.entities || []).length} legal entities &middot; ${d.plant_count || 0} plants</div>` : ""}<div class="c3-sub">${pill(h.custom_health || "n/a", { Green: "good", Amber: "warn", Red: "bad" }[h.custom_health] || "gray")} ${h.custom_account_tier || ""}</div></div></div>`;
			html += `<div class="c3-tiles">${tile("Live sheds", sheds.length, sheds.reduce((a, x) => a + (x.area_sqft || 0), 0).toLocaleString("en-IN") + " sq ft")}${tile("Rent per month", fmt(rent))}${tile("Outstanding", fmt(out), (d.receivables || []).length + " invoice(s)")}${tile("Margin", (d.profitability.margin_pct || 0) + "%", "on billed rent")}${tile("Next expiry", nextExp === 9999 ? "-" : nextExp + " days")}</div>`;
			if (multi && (d.entities || []).length) html += `<div class="c3-ents">${d.entities.map((e) => `<a class="c3-ent" data-c="${e.name}"><b>${e.name}</b><span>${pill(e.health || "n/a", { Green: "good", Amber: "warn", Red: "bad" }[e.health] || "gray")} ${e.tier || ""}</span><small>${e.sheds} live shed(s) &middot; ${fmt(e.rent)}/mo &middot; ${e.outstanding ? fmt(e.outstanding) + " due" : "nothing due"}</small></a>`).join("")}</div>`;
			html += gantt(d.gantt, d.gantt_bills, multi);
			html += `<div class="c3-cols">`;
			html += card("Open deals & quotes", tbl(["Document", "Client", "Value", "Status"], [...d.leads.map((x) => [link("Lead", x.name), x.company_name, money(x.custom_est_value), sp(x.status)]), ...d.opportunities.map((x) => [link("Opportunity", x.name), x.party_name, money(x.opportunity_amount), sp(x.status)]), ...d.quotes.map((x) => [link("Quotation", x.name), x.party_name, money(x.grand_total), sp(x.custom_quote_status)])]));
			html += card("Rent by shed", sheds.length < 2 ? "" : hbars(sheds.map((x) => ({ label: x.name + (multi && x.customer ? " · " + x.customer : ""), value: x.monthly_revenue || 0, text: money(x.monthly_revenue) }))), "c3-pad");
			html += card("Live sheds", tbl(["Shed", "Status", "Area", "Ends", "Left", "Rent / mo", "Margin"], sheds.map((s) => [link("Shed", s.name) + who(s), sp(s.status), (s.area_sqft || 0).toLocaleString("en-IN"), s.end_date, daysPill(s.days_to_end), money(s.monthly_revenue), (s.margin_pct || 0).toFixed(0) + "%"])));
			html += card("Purchase orders", tbl(["PO", "Stage", "Value", "Billed", "Balance"], d.sales_orders.map((s) => [link("Sales Order", s.name) + who(s), sp(s.custom_po_stage), money(s.grand_total), bar(s.per_billed), money(s.po_balance)])));
			html += card("Upcoming milestones", tbl(["PO", "Milestone", "Due", "Amount", "Status"], d.upcoming_milestones.map((m) => [m.so, m.milestone, m.due_date || "-", money(m.amount), sp(m.status)])));
			const tot = Object.values(ag).reduce((a, v) => a + v, 0) || 1, cols = { "0-30": "#f7931e", "31-60": "#e0680b", "61-90": "#c73a28", "90+": "#7a1d12", "not due": "#9aa0a6" };
			html += card("Receivables & ageing", !(d.receivables || []).length ? "" : `<div class="c3-dwrap">${donut(Object.entries(ag).map(([k, v]) => ({ v, c: cols[k] })), fmt(tot === 1 && !Object.values(ag).some((v) => v) ? 0 : tot), "total receivable")}<div class="c3-leg c3-legv">${Object.entries(ag).filter(([k, v]) => v).map(([k, v]) => `<span><i style="background:${cols[k]}"></i>${k} days<b>${fmt(v)}</b></span>`).join("")}</div></div>` + tbl(["Invoice", "Outstanding", "Due", "Reason"], d.receivables.map((i) => [link("Sales Invoice", i.name) + who(i), fmt(i.outstanding_amount), i.due_date, i.custom_stuck_reason ? pill(i.custom_stuck_reason, "warn") : ""])));
			html += card("Profitability", !d.profitability.revenue ? "" : `<div class="c3-dwrap">${donut([{ v: Math.max(0, d.profitability.margin_pct), c: "#27ae60" }, { v: Math.max(0, 100 - d.profitability.margin_pct), c: "#e5e7eb" }], d.profitability.margin_pct + "%", "margin")}<div class="c3-profit"><div class="c3-big ${d.profitability.revenue - d.profitability.cost < 0 ? "neg" : ""}">${fmt(d.profitability.revenue - d.profitability.cost)}</div><div class="c3-sub">net on billed rent</div></div></div>` + hbars([{ label: "Revenue", value: d.profitability.revenue, text: fmt(d.profitability.revenue), color: "#f7931e" }, { label: "Cost", value: d.profitability.cost, text: fmt(d.profitability.cost), color: "#5c636e" }]), "c3-pad");
			html += card("Contracts nearing expiry", !d.expiring.length ? "" : hbars(d.expiring.map((x) => ({ label: x.name, value: Math.max(3, 90 - Math.min(90, x.days_to_end)), text: x.days_to_end + " days left", color: x.days_to_end <= 30 ? "#c73a28" : x.days_to_end <= 60 ? "#f7931e" : "#27ae60" }))) + `<div class="c3-sub mt-2">Longer bar means closer to the end date.</div>`, "c3-pad");
			html += card("Material deployed", !d.material.length ? "" : hbars(d.material.slice(0, 8).map((m) => ({ label: m.item_code, value: m.qty, text: m.qty, color: "#5c636e" }))), "c3-pad");
			html += card("Repair history", tbl(["Shed", "Date", "Cause", "Cost", "Billable"], d.repairs.map((x) => [x.shed, x.repair_date, x.cause, money(x.cost), x.billable ? "Yes" : ""])));
			html += card("Compliance status", tbl(["Item", "Requirement", "Due", "Status"], d.compliance.map((c) => [link("Compliance Calendar Item", c.name), c.requirement, c.due_date, sp(c.status)])));
			html += card("Calls & collection promises", tbl(["Call", "Type", "Secs"], d.calls.map((c) => [c.name, c.type, c.duration])) + tbl(["Promise", "Date", "Amount", "Status"], d.promises.map((p) => [link("Promise to Pay", p.name), p.promised_date, money(p.promised_amount), sp(p.status)])));
			html += card("Cross-sell opportunities", !d.crosssell.length ? "" : d.crosssell.map((c) => `<div class="c3-x"><b>${c.plant_name}</b><div>${c.buys.map((b) => `<span class="c3-chip on">${b}</span>`).join("")}</div><small>Could also rent</small><div>${c.could_buy.map((b) => `<span class="c3-chip">${b}</span>`).join("")}</div></div>`).join(""), "c3-pad");
			html += `</div>`;
			$body.html(html);
			$body.find(".c3-ent").on("click", function () { f.group.set_value(""); f.customer.set_value($(this).data("c")); });
		});
	}
	if (frappe.route_options) { f.customer.set_value(frappe.route_options.customer); }
	load();
};
