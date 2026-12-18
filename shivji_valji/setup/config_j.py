"""Client-facing workspace layout: KPI cards, two charts, then grouped link cards (instead of a wall of tiles)."""
import json

import frappe

from shivji_valji.setup.config_i import ORDER, VIEWS

GROUPS = {
	"Management Cockpit": [("Portfolio & Cash", [("Report", "Portfolio Analysis"), ("Report", "Cash Flow Forecast"), ("Report", "Cost of Money"), ("Report", "Monthly Profit Trend")]),
		("Performance", [("Report", "Shed Profitability"), ("Report", "Revenue Concentration"), ("Report", "Order Book and Backlog"), ("Report", "Geographic Analysis")]),
		("Governance", [("Report", "Control Exceptions"), ("DocType", "Authority Violation"), ("DocType", "Early Start Approval"), ("DocType", "Internal Audit Sample")])],
	"Rental Performance": [("Utilisation & Yield", [("Report", "Material Utilisation"), ("Report", "Rental Yield by Product"), ("Report", "Fleet on Rent Movement"), ("Report", "Capacity Planning")]),
		("Revenue Quality", [("Report", "Revenue Mix and Value-added Services"), ("Report", "Price Realisation"), ("Report", "Income to Maintenance Ratio"), ("Report", "Shed Profitability")]),
		("Contracts & Clients", [("Report", "Order Book and Backlog"), ("Report", "Shed Contract Expiry"), ("Report", "Renewal Metrics"), ("Report", "Client Scorecard")]),
		("Records", [("DocType", "Shed"), ("DocType", "Shed Extension"), ("DocType", "Rental Costing")])],
	"Sales and CRM": [("Pipeline", [("DocType", "Lead"), ("DocType", "Opportunity"), ("DocType", "Quotation"), ("DocType", "Sales Order"), ("DocType", "Rental Costing")]),
		("Clients", [("Page", "customer-360|Customer 360"), ("DocType", "Customer"), ("DocType", "Client Plant"), ("DocType", "Contact"), ("DocType", "Account Plan"), ("DocType", "Reverse Auction")]),
		("Contract Set-up", [("DocType", "Handover Pack"), ("DocType", "Early Start Approval"), ("Report", "PO Stage Ageing"), ("Report", "PO Consumption")]),
		("Market Analysis", [("Report", "Project Lifecycle Funnel"), ("Report", "Quote Funnel by Industry"), ("Report", "Win Loss Analysis"), ("Report", "Seasonal Demand"), ("Report", "Price History"), ("Report", "Auction Analytics"), ("Report", "Cross-sell Gaps")])],
	"Billing and Collections": [("Billing", [("DocType", "Sales Invoice"), ("DocType", "Joint Measurement"), ("DocType", "Billing Flag"), ("DocType", "Revenue Treatment Rule"), ("DocType", "Payment Terms Template")]),
		("Collections", [("DocType", "Payment Entry"), ("DocType", "Promise to Pay"), ("DocType", "Call Log")]),
		("Analysis", [("Report", "Billing Exceptions"), ("Report", "Billing Reconciliation"), ("Report", "Receivables Ageing by Group"), ("Report", "Collection Efficiency and DSO"), ("Report", "Revenue Mix and Value-added Services"), ("Report", "Contract Billing Schedule")])],
	"Operations and Sheds": [("Site Execution", [("DocType", "Shed"), ("DocType", "Project"), ("DocType", "Site Daily Report"), ("DocType", "Site Diary Entry"), ("DocType", "Site Visit Log"), ("DocType", "Gate Pass")]),
		("Safety & Maintenance", [("DocType", "Site Checklist"), ("DocType", "Site Issue"), ("DocType", "Preventive Maintenance Task"), ("DocType", "Site Document")]),
		("Handover to Closure", [("DocType", "Shed Extension"), ("DocType", "Dismantling Plan"), ("DocType", "Material Reconciliation"), ("DocType", "Shed Closure Review")]),
		("Analysis", [("Report", "Safety and Site Quality Scorecard"), ("Report", "Labour Productivity"), ("Report", "Repeat Failure Analysis"), ("Report", "Maintenance Cost Trend"), ("Report", "Daily Cost Tracker"), ("Report", "Estimated vs Actual Cost"), ("Report", "Project KPI Tracker"), ("Report", "Cost Benchmark by Area Band")]),
		("My Work", [("Report", "My Work"), ("Report", "Team Work"), ("DocType", "Task Hand-off Settings"), ("DocType", "Cost Band Settings")])],
	"Stores and Logistics": [("Stock", [("DocType", "Item"), ("DocType", "Stock Entry"), ("DocType", "Warehouse")]),
		("Yard & Logistics", [("DocType", "Transport Trip"), ("DocType", "Warehouse Work Log"), ("DocType", "Material Upkeep Entry")]),
		("Analysis", [("Report", "Material Utilisation"), ("Report", "Idle and Slow Moving Stock"), ("Report", "In Transit Stock"), ("Report", "Job Work Ageing and Challan"), ("Report", "Upkeep Cost by Material"), ("Report", "Consumption vs Norm"), ("Report", "Fleet Utilisation"), ("Report", "Warehouse Output"), ("Report", "Transport Rate History")])],
	"HR and Compliance": [("Workforce", [("DocType", "Employee"), ("DocType", "Attendance"), ("DocType", "Attendance Lock"), ("DocType", "Worker Output Entry")]),
		("Client Compliance", [("DocType", "Compliance Calendar Item"), ("DocType", "Client Compliance Requirement"), ("DocType", "Gate Pass")]),
		("Analysis", [("Report", "Worker File Status"), ("Report", "Attendance Reconciliation"), ("Report", "Statutory Compliance Tracker"), ("Report", "Compliance Rejections")])],
	"Accounts and Finance": [("Accounting", [("DocType", "Journal Entry"), ("DocType", "Payment Entry"), ("DocType", "Payment Run"), ("DocType", "Month Close"), ("DocType", "Site Cost Allocation"), ("DocType", "Budget")]),
		("Reconciliation", [("Page", "bank-reconciliation|Bank Reconciliation Tool"), ("Report", "Bank Reconciliation Statement"), ("Report", "Bank Clearance Summary"), ("DocType", "Bank Transaction"), ("DocType", "Payment Reconciliation"), ("Report", "Tax Withholding Details"), ("Report", "TDS Computation Summary"), ("Report", "TDS Reconciliation"), ("Report", "Deferred Revenue and Expense")]),
		("Purchasing", [("DocType", "Supplier"), ("DocType", "Purchase Invoice"), ("DocType", "Authority Matrix"), ("DocType", "Expense Policy")]),
		("Analysis", [("Report", "Monthly Profit Trend"), ("Report", "Budget vs Actual by Shed"), ("Report", "Estimated vs Actual Cost"), ("Report", "Vendor Performance"), ("Report", "Spend Analysis"), ("Report", "Cost of Money"), ("Report", "Cash Flow Forecast")])],
}
BLURB = {"Management Cockpit": "Portfolio, cash and control at a glance", "Rental Performance": "Utilisation, yield, backlog and renewal risk", "Sales and CRM": "Enquiry to purchase order - pipeline, clients and market",
	"Billing and Collections": "Bill right, collect on time", "Operations and Sheds": "Sites, safety, maintenance and closure", "Stores and Logistics": "Reusable material yard, transit and job work",
	"HR and Compliance": "Workforce files, attendance and client compliance", "Accounts and Finance": "Vendors, budgets, cost control and month-end"}
ICON = {"Report": "chart-column", "DocType": "file-text", "Page": "id-card"}


def ok(t, n):
	if t == "Report":
		return frappe.db.exists("Report", n)
	if t == "Page":
		return frappe.db.exists("Page", n)
	if not frappe.db.exists("DocType", n):
		return False
	return frappe.get_meta(n).issingle or frappe.db.count(n) > 0


def build(ws):
	d = frappe.get_doc("Workspace", ws)
	# shortcuts = dashboards and special views only
	keep = {"Dashboard", "URL"}
	d.shortcuts = [s for s in d.shortcuts if s.type in keep]
	d.links = []
	groups = []
	for title, items in GROUPS[ws]:
		rows = []
		for t, n in items:
			link_to, label = (n.split("|") + [None])[:2] if t == "Page" else (n, n)
			if ok(t, link_to):
				rows.append((t, link_to, label or link_to))
		if rows:
			groups.append((title, rows))
	for title, rows in groups:
		d.append("links", {"type": "Card Break", "label": title})
		for t, link_to, label in rows:
			row = {"type": "Link", "label": label, "link_type": t, "link_to": link_to, "link_count": 0, "onboard": 0}
			if t == "Report":
				row["is_query_report"] = 1
				row["report_ref_doctype"] = frappe.db.get_value("Report", link_to, "ref_doctype")
			d.append("links", row)
	nc = [x.number_card_name for x in d.number_cards]; ch = [x.chart_name for x in d.charts][:4]
	d.charts = [c for c in d.charts if c.chart_name in ch]
	content = [{"id": "h", "type": "header", "data": {"text": f'<span class="h3"><b>{ws}</b></span>', "col": 12}}]
	for i, s in enumerate(d.shortcuts):
		content.append({"id": f"s{i}", "type": "shortcut", "data": {"shortcut_name": s.label, "col": 3}})
	if d.shortcuts:
		content.append({"id": "sp0", "type": "spacer", "data": {"col": 12}})
	for i, n in enumerate(nc):
		content.append({"id": f"n{i}", "type": "number_card", "data": {"number_card_name": n, "col": 4 if len(nc) in (3, 6) else 3}})
	for i, c in enumerate(ch):
		content.append({"id": f"c{i}", "type": "chart", "data": {"chart_name": c, "col": 6}})
	content.append({"id": "sp1", "type": "spacer", "data": {"col": 12}})
	for i, (title, rows) in enumerate(groups):
		content.append({"id": f"k{i}", "type": "card", "data": {"card_name": title, "col": 4}})
	d.content = json.dumps(content)
	d.save(ignore_permissions=True)
	return len(groups)


def sidebar():
	frappe.flags.in_migrate = True
	items = [{"type": "Link", "label": "Home", "link_type": "Workspace", "link_to": "Shivji Valji", "icon": "house", "child": 0, "collapsible": 1, "indent": 0},
		{"type": "Link", "label": "Customer 360", "link_type": "Page", "link_to": "customer-360", "icon": "id-card", "child": 0, "collapsible": 1, "indent": 0}]
	for ws in ORDER:
		d = frappe.get_doc("Workspace", ws)
		items.append({"type": "Section Break", "label": ws, "icon": d.icon, "collapsible": 1, "keep_closed": 0 if ws == "Management Cockpit" else 1, "indent": 0, "child": 0})
		items.append({"type": "Link", "label": "Overview", "link_type": "Workspace", "link_to": ws, "icon": "layout-dashboard", "child": 1, "collapsible": 1, "indent": 0})
		for s in d.shortcuts:
			r = {"type": "Link", "label": s.label, "child": 1, "collapsible": 1, "indent": 0}
			if s.type == "Dashboard":
				r.update(link_type="Dashboard", link_to=s.link_to, icon="chart-column")
			else:
				r.update(link_type="URL", url=s.url, icon="kanban" if "kanban" in s.url else "calendar" if "calendar" in s.url else "map-pin" if "map" in s.url else "gantt-chart")
			items.append(r)
		for l in d.links:
			if l.type == "Card Break":
				continue
			items.append({"type": "Link", "label": l.label, "link_type": l.link_type, "link_to": l.link_to, "icon": "bar-chart-3" if l.link_type == "Report" else "", "child": 1, "collapsible": 1, "indent": 0})
	items.append({"type": "Section Break", "label": "Setup and Control", "icon": "settings", "collapsible": 1, "keep_closed": 1, "indent": 0, "child": 0})
	for n in ["Shivji Valji Settings", "Authority Matrix", "Expense Policy", "Lead Tier Rule", "Revenue Treatment Rule"]:
		if frappe.db.exists("DocType", n):
			items.append({"type": "Link", "label": n, "link_type": "DocType", "link_to": n, "child": 1, "collapsible": 1, "indent": 0})
	frappe.db.delete("Sidebar Item", {"parent": "Shivji Valji"}); frappe.db.delete("Sidebar", {"name": "Shivji Valji"})
	frappe.get_doc({"doctype": "Sidebar", "title": "Shivji Valji", "module": "Shivji Valji", "app": "shivji_valji", "header_icon": "building", "standard": 0, "items": items}).insert(ignore_permissions=True)
	return len(items)


def run():
	for ws in ORDER:
		print(ws, build(ws))
	frappe.db.commit()
	print("sidebar", sidebar()); frappe.db.commit(); frappe.clear_cache()
