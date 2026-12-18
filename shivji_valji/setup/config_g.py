"""Industry workspaces (shed / temporary-structure rental) built from rental-business KPIs:
time & material utilisation (65-75% target), rental yield & rate realisation, income-to-maintenance ratio,
order book / renewal risk, DSO & collection efficiency, seasonality (monsoon / festive / summer works), HSE and statutory compliance."""
import json

import frappe

from shivji_valji.setup.config_a import RESULTS, step

PAL = ["#f7931e", "#c73a28", "#1f2328", "#2f80ed", "#27ae60", "#9b51e0", "#f2c94c", "#56ccf2"]

NCS = [  # label, doctype, function, field, filters, colour
	("Vendor Bills Outstanding", "Purchase Invoice", "Sum", "outstanding_amount", [["Purchase Invoice", "docstatus", "=", 1]], "Red"),
	("Purchases This Month", "Purchase Invoice", "Sum", "base_net_total", [["Purchase Invoice", "docstatus", "=", 1], ["Purchase Invoice", "posting_date", "Timespan", "this month"]], "Orange"),
	("Active Vendors", "Supplier", "Count", None, [["Supplier", "disabled", "=", 0]], "Blue"),
	("Stock Movements This Month", "Stock Entry", "Count", None, [["Stock Entry", "docstatus", "=", 1], ["Stock Entry", "posting_date", "Timespan", "this month"]], "Blue"),
	("Items Tracked", "Item", "Count", None, [["Item", "disabled", "=", 0]], "Purple"),
	("Critical Site Issues Open", "Site Issue", "Count", None, [["Site Issue", "status", "!=", "Closed"], ["Site Issue", "severity", "=", "Critical"]], "Red"),
	("Site Checklists Done (30d)", "Site Checklist", "Count", None, [["Site Checklist", "checked_on", "Timespan", "last 30 days"]], "Green"),
	("Compliance Items Rejected", "Compliance Calendar Item", "Count", None, [["Compliance Calendar Item", "status", "=", "Rejected"]], "Red"),
	("Compliance Items Accepted", "Compliance Calendar Item", "Count", None, [["Compliance Calendar Item", "status", "=", "Accepted"]], "Green"),
	("Site Reports This Month", "Site Daily Report", "Count", None, [["Site Daily Report", "report_date", "Timespan", "this month"]], "Orange"),
	("Quotations Won", "Quotation", "Count", None, [["Quotation", "status", "=", "Ordered"]], "Green"),
	("Quotations Lost", "Quotation", "Count", None, [["Quotation", "status", "=", "Lost"]], "Red"),
	("Open Gate Passes", "Gate Pass", "Count", None, [["Gate Pass", "status", "!=", "Issued"]], "Orange"),
	("Shed Revenue Billed (All Time)", "Shed", "Sum", "revenue_to_date", [], "Green"),
]
GROUP = [("Compliance by Status", "Compliance Calendar Item", "status", "Donut"), ("Stock Movements by Type", "Stock Entry", "stock_entry_type", "Donut"), ("Site Checklists by Template", "Site Checklist", "template", "Bar"),
	("Site Reports by Stage", "Site Daily Report", "stage", "Donut"), ("Transport Trips by Vehicle", "Transport Trip", "vehicle_type", "Bar"), ("Billing Flags by Status", "Billing Flag", "status", "Donut"), ("Sheds by Condition", "Shed", "condition", "Donut"),
	("Vendors by Group", "Supplier", "supplier_group", "Pie"), ("PM Tasks by Status", "Preventive Maintenance Task", "status", "Donut"), ("Promises to Pay by Status", "Promise to Pay", "status", "Donut")]
TS = [("Monthly Purchases", "Purchase Invoice", "Sum", "base_net_total", "posting_date", "Bar", [["Purchase Invoice", "docstatus", "=", 1]], "#1f2328"),
	("Monthly Site Reports", "Site Daily Report", "Count", None, "report_date", "Line", [["Site Daily Report", "docstatus", "=", 1]], "#27ae60"),
	("Monthly Quotations", "Quotation", "Count", None, "transaction_date", "Bar", [["Quotation", "docstatus", "=", 1]], "#2f80ed")]

WSX = {
	"Rental Performance": dict(icon="chart-no-axes-combined", color="orange", blurb="Utilisation, yield, backlog and renewal risk",
		nc=["Live Sheds", "Area Under Contract (sq ft)", "Contracts Ending in 30 Days", "Billed This Month (Net)", "Shed Revenue Billed (All Time)", "Receivables Outstanding"],
		ch=["Sheds by Product", "Monthly Rent Billing", "Sheds by Condition", "Sheds by Status"],
		sc=[("Material Utilisation", "Report"), ("Rental Yield by Product", "Report"), ("Order Book and Backlog", "Report"), ("Revenue Concentration", "Report"), ("Shed Profitability", "Report"), ("Income to Maintenance Ratio", "Report"),
			("Renewal Metrics", "Report"), ("Capacity Planning", "Report"), ("Shed Contract Expiry", "Report"), ("Price Realisation", "Report"), ("Shed", "DocType"), ("Shed Extension", "DocType"), ("Rental Costing", "DocType")]),
	"Procurement and Vendors": dict(icon="shopping-cart", color="blue", blurb="Buy right: vendors, spend and shed budgets",
		nc=["Vendor Bills Outstanding", "Purchases This Month", "Active Vendors", "Open Authority Violations"], ch=["Monthly Purchases", "Vendors by Group"],
		sc=[("Vendor Performance", "Report"), ("Budget vs Actual by Shed", "Report"), ("Spend Analysis", "Report"), ("Price History", "Report"), ("Supplier", "DocType"), ("Purchase Invoice", "DocType"), ("Payment Run", "DocType"), ("Costing Benchmark", "DocType"), ("Authority Matrix", "DocType")]),
	"Inventory and Material Yard": dict(icon="package", color="yellow", blurb="Reusable materials, transit, job work and upkeep cycles",
		nc=["Stock Movements This Month", "Items Tracked", "Overdue PM Tasks"], ch=["Stock Movements by Type", "Transport Trips by Vehicle", "Monthly Quotations"],
		sc=[("Material Utilisation", "Report"), ("Idle and Slow Moving Stock", "Report"), ("In Transit Stock", "Report"), ("Job Work Ageing and Challan", "Report"), ("Upkeep Cost by Material", "Report"), ("Consumption vs Norm", "Report"), ("Fleet Utilisation", "Report"), ("Warehouse Output", "Report"),
			("Item", "DocType"), ("Stock Entry", "DocType"), ("Warehouse", "DocType"), ("Material Upkeep Entry", "DocType"), ("Warehouse Work Log", "DocType"), ("Transport Trip", "DocType")]),
	"Safety and Quality": dict(icon="shield-check", color="green", blurb="Site safety, checklists and preventive maintenance",
		nc=["Open Site Issues", "Critical Site Issues Open", "Overdue PM Tasks", "Site Checklists Done (30d)"], ch=["Site Issues by Severity", "Site Checklists by Template", "PM Tasks by Status"],
		sc=[("Safety and Site Quality Scorecard", "Report"), ("Repeat Failure Analysis", "Report"), ("Maintenance Cost Trend", "Report"), ("Income to Maintenance Ratio", "Report"), ("Site Issue", "DocType"), ("Site Checklist", "DocType"), ("Site Checklist Template", "DocType"), ("Preventive Maintenance Task", "DocType"), ("Gate Pass", "DocType")]),
	"Compliance and Statutory": dict(icon="badge-check", color="purple", blurb="Client compliance packs, worker files and audit trail",
		nc=["Compliance Items Pending", "Compliance Items Rejected", "Compliance Items Accepted", "Workers with Incomplete File", "Open Gate Passes"], ch=["Compliance by Status", "Employees by Worker Type"],
		sc=[("Statutory Compliance Tracker", "Report"), ("Compliance Rejections", "Report"), ("Worker File Status", "Report"), ("Attendance Reconciliation", "Report"), ("Compliance Calendar Item", "DocType"), ("Client Compliance Requirement", "DocType"), ("Attendance Lock", "DocType"), ("Gate Pass", "DocType"), ("Internal Audit Sample", "DocType")]),
	"Market Intelligence": dict(icon="radar", color="cyan", blurb="Seasonality, funnel, win/loss and industry mix",
		nc=["Open Pipeline Value", "Open Leads", "Quotations Won", "Quotations Lost", "Open Quotations"], ch=["Monthly New Leads", "Leads by Industry", "Customers by Industry", "Quotations by Status"],
		sc=[("Seasonal Demand", "Report"), ("Quote Funnel by Industry", "Report"), ("Win Loss Analysis", "Report"), ("Geographic Analysis", "Report"), ("Auction Analytics", "Report"), ("Cross-sell Gaps", "Report"), ("Lead", "DocType"), ("Opportunity", "DocType"), ("Reverse Auction", "DocType"), ("Account Plan", "DocType")]),
	"Site Delivery": dict(icon="hard-hat", color="red", blurb="Daily progress, productivity, handover and closure",
		nc=["Site Reports This Month", "Open Site Issues", "Open Billing Flags"], ch=["Monthly Site Reports", "Site Reports by Stage", "Billing Flags by Status"],
		sc=[("Labour Productivity", "Report"), ("Daily Cost Tracker", "Report"), ("Billing Reconciliation", "Report"), ("Site Daily Report", "DocType"), ("Site Diary Entry", "DocType"), ("Site Visit Log", "DocType"), ("Joint Measurement", "DocType"), ("Handover Pack", "DocType"), ("Dismantling Plan", "DocType"), ("Material Reconciliation", "DocType"), ("Shed Closure Review", "DocType")]),
}
EXTRA = {"Accounts and Finance": [("Monthly Profit Trend", "Report"), ("Collection Efficiency and DSO", "Report")], "Billing and Collections": [("Collection Efficiency and DSO", "Report")], "Management Cockpit": [("Monthly Profit Trend", "Report"), ("Revenue Concentration", "Report"), ("Order Book and Backlog", "Report")]}


@step
def assets():
	for lbl, dt, fn, fld, flt_, color in NCS:
		if frappe.db.exists("Number Card", lbl):
			frappe.delete_doc("Number Card", lbl, force=1)
		d = {"doctype": "Number Card", "name": lbl, "label": lbl, "type": "Document Type", "document_type": dt, "function": fn, "filters_json": json.dumps(flt_), "is_public": 1, "show_percentage_stats": 0, "color": color, "module": "Shivji Valji"}
		if fld:
			d["aggregate_function_based_on"] = fld
		frappe.get_doc(d).insert(ignore_permissions=True)
	for lbl, dt, fld, typ in GROUP:
		if frappe.db.exists("Dashboard Chart", lbl):
			frappe.delete_doc("Dashboard Chart", lbl, force=1)
		frappe.get_doc({"doctype": "Dashboard Chart", "name": lbl, "chart_name": lbl, "chart_type": "Group By", "document_type": dt, "group_by_type": "Count", "group_by_based_on": fld, "type": typ, "is_public": 1, "filters_json": "[]", "module": "Shivji Valji",
			"timeseries": 0, "number_of_groups": 8, "custom_options": json.dumps({"colors": PAL, "height": 260})}).insert(ignore_permissions=True)
	for lbl, dt, fn, fld, dtf, typ, flt_, color in TS:
		if frappe.db.exists("Dashboard Chart", lbl):
			frappe.delete_doc("Dashboard Chart", lbl, force=1)
		d = {"doctype": "Dashboard Chart", "name": lbl, "chart_name": lbl, "chart_type": fn, "document_type": dt, "based_on": dtf, "type": typ, "is_public": 1, "timeseries": 1, "time_interval": "Monthly", "timespan": "Last Year", "filters_json": json.dumps(flt_), "module": "Shivji Valji",
			"color": color, "custom_options": json.dumps({"colors": [color], "height": 260, "lineOptions": {"regionFill": 1}, "barOptions": {"spaceRatio": 0.4}})}
		if fld:
			d["value_based_on"] = fld
		frappe.get_doc(d).insert(ignore_permissions=True)


def _exists(t, n):
	return frappe.db.exists({"DocType": "DocType", "Report": "Report", "Page": "Page"}[t], n)


@step
def workspaces():
	for name, spec in WSX.items():
		if frappe.db.exists("Workspace", name):
			frappe.delete_doc("Workspace", name, force=1)
		nc = [n for n in spec["nc"] if frappe.db.exists("Number Card", n)]; ch = [c for c in spec["ch"] if frappe.db.exists("Dashboard Chart", c)]
		content = [{"id": "h", "type": "header", "data": {"text": f'<span class="h3"><b>{name}</b></span> <span class="text-muted"> - {spec["blurb"]}</span>', "col": 12}}]
		for i, n in enumerate(nc):
			content.append({"id": f"n{i}", "type": "number_card", "data": {"number_card_name": n, "col": 4 if len(nc) % 3 == 0 or len(nc) == 6 else 3}})
		for i, c in enumerate(ch):
			content.append({"id": f"c{i}", "type": "chart", "data": {"chart_name": c, "col": 6}})
		content.append({"id": "h2", "type": "header", "data": {"text": '<span class="h5"><b>Reports &amp; records</b></span>', "col": 12}})
		sc = []
		for lbl, ty in spec["sc"]:
			if not _exists(ty, lbl) or (ty == "DocType" and not frappe.get_meta(lbl).issingle and frappe.db.count(lbl) == 0):
				continue
			s = {"label": lbl, "type": ty, "link_to": lbl, "color": spec["color"]}
			if ty == "DocType":
				s["doc_view"] = "List"
			if ty == "Report":
				s["is_query_report"] = 1
			sc.append(s); content.append({"id": f"s{len(sc)}", "type": "shortcut", "data": {"shortcut_name": lbl, "col": 3}})
		frappe.get_doc({"doctype": "Workspace", "name": name, "label": name, "title": name, "module": "Shivji Valji", "public": 1, "icon": spec["icon"], "indicator_color": spec["color"], "content": json.dumps(content),
			"number_cards": [{"label": n, "number_card_name": n} for n in nc], "charts": [{"label": c, "chart_name": c} for c in ch], "shortcuts": sc}).insert(ignore_permissions=True)
	for ws, extra in EXTRA.items():
		d = frappe.get_doc("Workspace", ws); have = {s.link_to for s in d.shortcuts}; c = json.loads(d.content)
		for lbl, ty in extra:
			if lbl not in have and _exists(ty, lbl):
				d.append("shortcuts", {"label": lbl, "type": ty, "link_to": lbl, "is_query_report": 1}); c.append({"id": "x_" + frappe.scrub(lbl), "type": "shortcut", "data": {"shortcut_name": lbl, "col": 3}})
		d.content = json.dumps(c); d.save(ignore_permissions=True)


def run():
	assets(); workspaces()
	print("\n".join(f"{n}: {r}" for n, r in RESULTS))
