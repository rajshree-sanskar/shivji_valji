// Material Reconciliation: movement-driven figures, "Fetch from Stock Movements" button and the calculation popups.
(function () {
	if (!window.sv_register_fields) return;
	const n = sv_n, c = sv_c;
	const e = (s) => frappe.utils.escape_html(String(s == null ? "" : s));
	const b = (s) => `<b>${s}</b>`;
	const sum = (rows, f) => (rows || []).reduce((s, r) => s + flt(r[f]), 0);
	const nm = (r) => e(r.item || `Row ${r.idx}`);
	const fetched = (r) => flt(r.dispatched_qty) || flt(r.received_at_site_qty) || flt(r.sent_back_qty) || flt(r.received_in_yard_qty);

	const FETCH_NOTE = "Figures come from submitted Stock Entries of the shed's site warehouse. Use Fetch from Stock Movements to refresh them.";
	const ROWS = {
		dispatched_qty: "Stock Entry rows that sent the material from the yard or stores towards the site: rows moving into the site warehouse in one step, plus rows moving into Goods In Transit on an entry tagged with this shed.",
		received_at_site_qty: "Stock Entry rows that booked the material into the site warehouse (from the yard or from Goods In Transit).",
		sent_back_qty: "Stock Entry rows moving material out of the site warehouse to the yard, stores or Goods In Transit.",
		received_in_yard_qty: "Stock Entry rows that booked the returned material into the yard or stores: from the site warehouse in one step, or from Goods In Transit on an entry tagged with this shed.",
		consumed_qty: "Stock Entry rows moving material out of the site warehouse to Scrap and Loss, or issued / consumed from it.",
		damaged_qty: "Stock Entry rows moving material out of the site warehouse to the Damaged Material warehouse.",
		lost_qty: "Stock Entry rows moving material out of the site warehouse to the Lost Material warehouse.",
	};
	const at_site = (r) => flt(r.received_at_site_qty) - flt(r.sent_back_qty) - flt(r.consumed_qty) - flt(r.damaged_qty) - flt(r.lost_qty);
	const balance = (r) => flt(r.issued_qty) - flt(r.returned_qty) - flt(r.consumed_qty) - flt(r.damaged_qty) - flt(r.lost_qty);

	const specs = {
		"Material Reconciliation": {
			total_variance_value: {
				f: "Σ Variance Value of all lines (Variance Qty x Valuation Rate), where Variance Qty = Issued − Returned − Consumed − Damaged − Lost and Issued = dispatched from the yard, Returned = received back in the yard",
				note: "Positive and negative lines net off. A sign-off note is mandatory on submit when the total is not zero. Material still at site counts as variance until it is returned.",
				calc: (d) => (d.lines || []).map((l) => [nm(l), `${n(l.variance_qty, 2)} x ${c(l.rate, 2)} = ${c(l.variance_value, 2)}`]).concat([["Total", b(c(d.total_variance_value, 2))]]),
			},
		},
		"Material Reconciliation Line": {
			dispatched_qty: {
				f: "Σ qty of Stock Entry rows sent from the yard or stores towards this shed (single step into the site warehouse, or into Goods In Transit on an entry tagged with this shed)",
				note: ROWS.dispatched_qty + " " + FETCH_NOTE,
				row: nm,
				calc: (r) => (fetched(r) ? `Dispatched ${b(n(r.dispatched_qty, 2))}` : "Not fetched from stock movements yet"),
			},
			received_at_site_qty: {
				f: "Σ qty of Stock Entry rows booked into the shed's site warehouse",
				note: ROWS.received_at_site_qty + " " + FETCH_NOTE,
				row: nm,
				calc: (r) => (fetched(r) ? `Received at site ${b(n(r.received_at_site_qty, 2))}` : "Not fetched from stock movements yet"),
			},
			short_in_transit_qty: {
				f: "Dispatched − Received at Site",
				note: "Material sent but not booked in at site: short deliveries, or still on the road in Goods In Transit.",
				row: nm,
				calc: (r) => `${n(r.dispatched_qty, 2)} − ${n(r.received_at_site_qty, 2)} = ${b(n(r.short_in_transit_qty, 2))}`,
			},
			sent_back_qty: {
				f: "Σ qty of Stock Entry rows moving out of the site warehouse to the yard, stores or Goods In Transit",
				note: ROWS.sent_back_qty + " " + FETCH_NOTE,
				row: nm,
				calc: (r) => (fetched(r) ? `Sent back ${b(n(r.sent_back_qty, 2))}` : "Not fetched from stock movements yet"),
			},
			received_in_yard_qty: {
				f: "Σ qty of Stock Entry rows booking the returned material into the yard or stores",
				note: ROWS.received_in_yard_qty + " " + FETCH_NOTE,
				row: nm,
				calc: (r) => (fetched(r) ? `Received in yard ${b(n(r.received_in_yard_qty, 2))}` : "Not fetched from stock movements yet"),
			},
			short_on_return_qty: {
				f: "Sent Back from Site − Received in Yard",
				note: "Material that left the site but was not booked in at the yard.",
				row: nm,
				calc: (r) => `${n(r.sent_back_qty, 2)} − ${n(r.received_in_yard_qty, 2)} = ${b(n(r.short_on_return_qty, 2))}`,
			},
			issued_qty: {
				f: "Issued = Dispatched from Yard (when filled by Fetch from Stock Movements; can be typed over)",
				note: "Issued is what the yard released to the site, so a short delivery stays visible in the variance.",
				row: nm,
				calc: (r) => (fetched(r) ? `Dispatched ${n(r.dispatched_qty, 2)} → Issued ${b(n(r.issued_qty, 2))}` : `Entered by hand: ${b(n(r.issued_qty, 2))}`),
			},
			returned_qty: {
				f: "Returned = Received in Yard (when filled by Fetch from Stock Movements; can be typed over)",
				note: "Returned is what the yard actually booked back, so a short return stays visible in the variance.",
				row: nm,
				calc: (r) => (fetched(r) ? `Received in yard ${n(r.received_in_yard_qty, 2)} → Returned ${b(n(r.returned_qty, 2))}` : `Entered by hand: ${b(n(r.returned_qty, 2))}`),
			},
			consumed_qty: {
				f: "Σ qty of Stock Entry rows moving material out of the site warehouse to Scrap and Loss, or issued / consumed from it",
				note: ROWS.consumed_qty + " " + FETCH_NOTE,
				row: nm,
				calc: (r) => `Consumed ${b(n(r.consumed_qty, 2))}`,
			},
			damaged_qty: {
				f: "Σ qty of Stock Entry rows moving material from the site warehouse to the Damaged Material warehouse",
				note: ROWS.damaged_qty + " " + FETCH_NOTE,
				row: nm,
				calc: (r) => `Damaged ${b(n(r.damaged_qty, 2))}`,
			},
			lost_qty: {
				f: "Σ qty of Stock Entry rows moving material from the site warehouse to the Lost Material warehouse",
				note: ROWS.lost_qty + " " + FETCH_NOTE,
				row: nm,
				calc: (r) => `Lost ${b(n(r.lost_qty, 2))}`,
			},
			balance_qty: {
				f: "Issued − Returned − Consumed − Damaged − Lost",
				note: "Material still to be accounted for at the client site. A short delivery and a short return stay inside the balance. It is the same quantity as the variance.",
				row: nm,
				calc: (r) => {
					const t = `${n(r.issued_qty, 2)} − ${n(r.returned_qty, 2)} − ${n(r.consumed_qty, 2)} − ${n(r.damaged_qty, 2)} − ${n(r.lost_qty, 2)} = ${b(n(r.balance_qty, 2))}`;
					if (!fetched(r)) return t;
					return `${t}<br>${n(r.short_in_transit_qty, 2)} short in transit + ${n(r.short_on_return_qty, 2)} short on return + ${n(at_site(r), 2)} physically at site`;
				},
			},
			rate: {
				f: "Quantity-weighted average valuation rate of the Stock Entry rows booked into the site warehouse (falls back to the dispatch rows, then the site warehouse stock rate, then the item's valuation rate)",
				row: nm,
				calc: (r) => `Valuation rate ${b(c(r.rate, 2))}`,
			},
			variance_qty: {
				f: "Issued Qty − Returned Qty − Consumed Qty − Damaged Qty − Lost Qty",
				note: "Same as Balance at Site. With figures from stock movements this equals: short in transit + short on return + material still at site.",
				row: nm,
				calc: (r) => {
					const t = `${n(r.issued_qty, 2)} − ${n(r.returned_qty, 2)} − ${n(r.consumed_qty, 2)} − ${n(r.damaged_qty, 2)} − ${n(r.lost_qty, 2)} = ${b(n(r.variance_qty, 2))}`;
					if (!fetched(r)) return t;
					return `${t}<br>${n(r.short_in_transit_qty, 2)} short in transit + ${n(r.short_on_return_qty, 2)} short on return + ${n(at_site(r), 2)} still at site`;
				},
			},
			variance_value: {
				f: "Variance Qty x Valuation Rate",
				row: nm,
				calc: (r) => `${n(r.variance_qty, 2)} x ${c(r.rate, 2)} = ${b(c(r.variance_value, 2))}`,
			},
		},
	};
	sv_register_fields(specs);
	sv_register_parents(["Material Reconciliation"]);

	const fetch = (frm, quiet) => {
		if (!frm.doc.shed || frm.doc.docstatus !== 0) return;
		return frappe.call({ method: "shivji_valji.matrecon.fetch_movements", args: { shed: frm.doc.shed }, freeze: !quiet, freeze_message: __("Reading stock movements...") }).then((r) => {
			const res = r.message || {};
			if (!res.warehouse) {
				frappe.show_alert({ message: __("This shed has no site warehouse yet"), indicator: "orange" });
				return;
			}
			const design = {};
			(frm.doc.lines || []).forEach((l) => l.design_qty && (design[l.item] = l.design_qty));
			frm.clear_table("lines");
			let total = 0;
			(res.lines || []).forEach((l) => {
				const row = frm.add_child("lines", Object.assign({}, l, { design_qty: design[l.item] || 0 }));
				row.balance_qty = balance(row);
				row.variance_qty = row.balance_qty;
				row.variance_value = row.variance_qty * flt(row.rate);
				total += row.variance_value;
			});
			frm.clear_table("movements");
			(res.movements || []).forEach((m) => frm.add_child("movements", m));
			frm.doc.total_variance_value = total;
			frm.refresh_fields();
			frm.dirty();
			frappe.show_alert({ message: __("{0} materials and {1} movements read from stock", [(res.lines || []).length, (res.movements || []).length]), indicator: "green" });
		});
	};

	frappe.ui.form.on("Material Reconciliation", {
		refresh(frm) {
			if (frm.doc.docstatus !== 0) return;
			frm.add_custom_button(__("Fetch from Stock Movements"), () => fetch(frm));
			if (frm.is_new() && frm.doc.shed && !(frm.doc.lines || []).length) fetch(frm, true);
		},
		shed(frm) {
			if (frm.is_new() && frm.doc.shed && !(frm.doc.lines || []).length) fetch(frm, true);
		},
	});
})();
