"""Industry look & feel: custom home blocks, KPI cards, charts, branding."""
import json

import frappe

from shivji_valji.setup.config_a import RESULTS, step

HERO_HTML = """<div class="sv-hero" style="background-image:url(/assets/shivji_valji/images/peb2.jpg)"><div class="in">
<h2>Shivji Valji Sheds</h2><p>Temporary, permanent &amp; specialty shed rentals for India's plants, ports, infra and events - from enquiry to dismantling, in one system.</p>
<div class="sv-kpis"><div class="sv-kpi"><b id="k-live">-</b><span>Live sheds</span></div><div class="sv-kpi"><b id="k-area">-</b><span>Sq ft deployed</span></div>
<div class="sv-kpi"><b id="k-rev">-</b><span>Billed this month</span></div><div class="sv-kpi"><b id="k-out">-</b><span>Receivable</span></div>
<div class="sv-kpi"><b id="k-end">-</b><span>Ending in 30 days</span></div><div class="sv-kpi"><b id="k-cus">-</b><span>Client groups</span></div></div></div></div>"""
HERO_JS = """const fmt=(n)=>n>=1e7?(n/1e7).toFixed(2)+' Cr':n>=1e5?(n/1e5).toFixed(2)+' L':Math.round(n).toLocaleString('en-IN');
frappe.call('shivji_valji.home.data').then(r=>{const d=r.message||{};const q=(i)=>root_element.querySelector(i);
q('#k-live').innerText=d.live;q('#k-area').innerText=fmt(d.area);q('#k-rev').innerText='₹'+fmt(d.rev);q('#k-out').innerText='₹'+fmt(d.out);q('#k-end').innerText=d.ending;q('#k-cus').innerText=d.customers;});"""

PROD = [("Temporary Sheds", "monsoon.jpg", "Tarpaulin | Hybrid | PVC | Warehouse", "Temporary Sheds"), ("Permanent & Industrial", "peb2.jpg", "PEB | MS Wide Span | GI | Tin", "Permanent & Industrial Sheds"),
	("Specialty Structures", "german.jpg", "German Hangar Tents | Domes", "Specialty Structures"), ("Reusable Material Yard", "mstruss.jpg", "Trusses | Bamboo | Tarpaulin | Sheets", "Reusable Material")]
PROD_HTML = '<div class="sv-sec">What we rent</div><div class="sv-grid">' + "".join(
	f'<a class="sv-card" style="background-image:url(/assets/shivji_valji/images/{img})" href="/desk/item?item_group={g.replace("&", "%26")}"><div class="cap"><b>{t}</b><small>{sub}</small></div></a>' for t, img, sub, g in PROD) + "</div>"
IND_HTML = '<div class="sv-sec">Industries we serve</div><div class="sv-ind" id="ind">loading...</div>'
IND_JS = """frappe.call('shivji_valji.home.data').then(r=>{const el=root_element.querySelector('#ind');el.innerHTML=((r.message||{}).industries||[]).map(i=>`<a class="sv-chip" href="/desk/customer?industry=${encodeURIComponent(i.industry)}">${i.industry}<i>${i.c}</i></a>`).join('')||'No data';});"""

NCS = [("Billed This Month (Net)", "Sales Invoice", "Sum", "base_net_total", [["Sales Invoice", "docstatus", "=", 1], ["Sales Invoice", "is_return", "=", 0], ["Sales Invoice", "posting_date", "Timespan", "this month"]], "Orange"),
	("Receivables Outstanding", "Sales Invoice", "Sum", "outstanding_amount", [["Sales Invoice", "docstatus", "=", 1]], "Red"),
	("Collections This Month", "Payment Entry", "Sum", "paid_amount", [["Payment Entry", "docstatus", "=", 1], ["Payment Entry", "payment_type", "=", "Receive"], ["Payment Entry", "posting_date", "Timespan", "this month"]], "Green"),
	("Area Under Contract (sq ft)", "Shed", "Sum", "area_sqft", [["Shed", "status", "in", ["Live", "Extension"]]], "Blue"),
	("Active Client Groups", "Customer", "Count", None, [["Customer", "disabled", "=", 0]], "Purple"),
	("Open Pipeline Value", "Lead", "Sum", "custom_est_value", [["Lead", "status", "in", ["Lead", "Open", "Replied", "Opportunity", "Quotation", "Interested"]]], "Cyan")]
CHS = [("Monthly Rent Billing", "Sales Invoice", "Sum", "base_net_total", "posting_date", "Bar", [["Sales Invoice", "docstatus", "=", 1], ["Sales Invoice", "is_return", "=", 0]], "#f7931e"),
	("Monthly Collections", "Payment Entry", "Sum", "paid_amount", "posting_date", "Line", [["Payment Entry", "docstatus", "=", 1], ["Payment Entry", "payment_type", "=", "Receive"]], "#c73a28"),
	("Monthly New Leads", "Lead", "Count", None, "creation", "Line", [], "#1f2328")]
GCH = [("Customers by Industry", "Customer", "industry", "Donut"), ("Leads by Industry", "Lead", "industry", "Bar"), ("Quotations by Status", "Quotation", "status", "Donut"), ("Sheds by Client Industry", "Client Plant", "industry", "Bar")]

ICONS = {"Management Cockpit": ("gauge", "orange"), "Rental Performance": ("chart-no-axes-combined", "orange"), "Sales and CRM": ("handshake", "blue"), "Billing and Collections": ("receipt", "red"), "Operations and Sheds": ("warehouse", "green"),
	"Stores and Logistics": ("truck", "yellow"), "HR and Compliance": ("users", "purple"), "Accounts and Finance": ("landmark", "cyan"), "Shivji Valji": ("house", "orange")}


@step
def blocks():
	for nm, html, js in (("SV Hero", HERO_HTML, HERO_JS), ("SV Product Lines", PROD_HTML, ""), ("SV Industries", IND_HTML, IND_JS)):
		if frappe.db.exists("Custom HTML Block", nm):
			frappe.delete_doc("Custom HTML Block", nm, force=1)
		frappe.get_doc({"doctype": "Custom HTML Block", "name": nm, "html": html, "script": js, "style": "", "private": 0}).insert(ignore_permissions=True)


@step
def cards():
	for lbl, dt, fn, fld, flt, color in NCS:
		if frappe.db.exists("Number Card", lbl):
			frappe.delete_doc("Number Card", lbl, force=1)
		d = {"doctype": "Number Card", "name": lbl, "label": lbl, "type": "Document Type", "document_type": dt, "function": fn, "filters_json": json.dumps(flt), "is_public": 1, "show_percentage_stats": 1, "stats_time_interval": "Monthly", "color": color, "module": "Shivji Valji"}
		if fld:
			d["aggregate_function_based_on"] = fld
		frappe.get_doc(d).insert(ignore_permissions=True)
	for lbl, dt, fn, fld, dtf, typ, flt, color in CHS:
		if frappe.db.exists("Dashboard Chart", lbl):
			frappe.delete_doc("Dashboard Chart", lbl, force=1)
		d = {"doctype": "Dashboard Chart", "name": lbl, "chart_name": lbl, "chart_type": fn, "document_type": dt, "based_on": dtf, "type": typ, "is_public": 1, "timeseries": 1, "time_interval": "Monthly", "timespan": "Last Year",
			"filters_json": json.dumps(flt), "module": "Shivji Valji", "color": color}
		if fld:
			d["value_based_on"] = fld
		frappe.get_doc(d).insert(ignore_permissions=True)
	for lbl, dt, fld, typ in GCH:
		if frappe.db.exists("Dashboard Chart", lbl):
			frappe.delete_doc("Dashboard Chart", lbl, force=1)
		frappe.get_doc({"doctype": "Dashboard Chart", "name": lbl, "chart_name": lbl, "chart_type": "Group By", "document_type": dt, "group_by_type": "Count", "group_by_based_on": fld, "type": typ, "is_public": 1, "filters_json": "[]", "module": "Shivji Valji", "timeseries": 0, "number_of_groups": 8}).insert(ignore_permissions=True)


@step
def home():
	nc = [n[0] for n in NCS]; ch = [c[0] for c in CHS] + [g[0] for g in GCH]
	content = [{"id": "hero", "type": "custom_block", "data": {"custom_block_name": "SV Hero", "col": 12}}, {"id": "sp1", "type": "spacer", "data": {"col": 12}}]
	for i, n in enumerate(nc):
		content.append({"id": f"n{i}", "type": "number_card", "data": {"number_card_name": n, "col": 4}})
	content.append({"id": "h1", "type": "header", "data": {"text": '<span class="h5"><b>Revenue &amp; cash</b></span>', "col": 12}})
	for i, c in enumerate(ch[:2]):
		content.append({"id": f"c{i}", "type": "chart", "data": {"chart_name": c, "col": 6}})
	content += [{"id": "prod", "type": "custom_block", "data": {"custom_block_name": "SV Product Lines", "col": 12}}, {"id": "sp2", "type": "spacer", "data": {"col": 12}},
		{"id": "h2", "type": "header", "data": {"text": '<span class="h5"><b>Market &amp; pipeline</b></span>', "col": 12}}]
	for i, c in enumerate(ch[2:]):
		content.append({"id": f"d{i}", "type": "chart", "data": {"chart_name": c, "col": 4 if i < 3 else 6}})
	content.append({"id": "h3", "type": "header", "data": {"text": '<span class="h5"><b>Jump to your workspace</b></span>', "col": 12}})
	sc = []
	for i, w in enumerate([k for k in ICONS if k != "Shivji Valji"]):
		content.append({"id": f"s{i}", "type": "shortcut", "data": {"shortcut_name": w, "col": 3}})
		sc.append({"label": w, "type": "URL", "url": "/desk/" + frappe.scrub(w).replace("_", "-"), "color": ICONS[w][1]})
	if frappe.db.exists("Workspace", "Shivji Valji"):
		frappe.delete_doc("Workspace", "Shivji Valji", force=1)
	frappe.get_doc({"doctype": "Workspace", "name": "Shivji Valji", "label": "Shivji Valji", "title": "Shivji Valji", "module": "Shivji Valji", "public": 1, "icon": "house", "indicator_color": "orange", "sequence_id": 1, "content": json.dumps(content),
		"custom_blocks": [{"label": b, "custom_block_name": b} for b in ("SV Hero", "SV Product Lines")], "number_cards": [{"label": n, "number_card_name": n} for n in nc],
		"charts": [{"label": c, "chart_name": c} for c in ch], "shortcuts": sc}).insert(ignore_permissions=True)
	for i, (w, (ic, col)) in enumerate(ICONS.items()):
		if frappe.db.exists("Workspace", w):
			frappe.db.set_value("Workspace", w, {"icon": ic, "indicator_color": col, "sequence_id": i + 1})


@step
def branding():
	ws = frappe.get_doc("Website Settings")
	ws.app_name = "Shivji Valji Sheds"
	ws.app_logo = "/assets/shivji_valji/images/shivji-logo.png"
	ws.splash_image = "/assets/shivji_valji/images/shivji-logo.png"
	ws.favicon = "/assets/shivji_valji/images/shivji-logo.png"
	ws.footer_powered = "Shivji Valji Sheds Pvt. Ltd. - Shelter that moves with your business"
	ws.save(ignore_permissions=True)
	ss = frappe.get_doc("System Settings")
	ss.app_name = "Shivji Valji Sheds"
	ss.save(ignore_permissions=True)
	nb = frappe.get_doc("Navbar Settings")
	nb.app_logo = "/assets/shivji_valji/images/shivji-logo.png"
	nb.save(ignore_permissions=True)


def run():
	blocks(); cards(); home(); branding()
	print("\n".join(f"{n}: {r}" for n, r in RESULTS))
