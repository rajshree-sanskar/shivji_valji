"""Role dashboards (R110), requirement traceability map, final switches."""
import json

import frappe

from shivji_valji.setup.config_a import RESULTS, step

NC = [
	("Open Leads", "Lead", [["Lead", "status", "in", ["Lead", "Open", "Replied", "Opportunity"]]], "Blue"),
	("Open Quotations", "Quotation", [["Quotation", "docstatus", "=", 1], ["Quotation", "status", "=", "Open"]], "Blue"),
	("Live Sheds", "Shed", [["Shed", "status", "in", ["Live", "Extension"]]], "Green"),
	("Contracts Ending in 30 Days", "Shed", [["Shed", "status", "in", ["Live", "Extension"]], ["Shed", "days_to_end", "<=", 30]], "Red"),
	("Draft Invoices to Review", "Sales Invoice", [["Sales Invoice", "docstatus", "=", 0]], "Orange"),
	("Overdue Invoices", "Sales Invoice", [["Sales Invoice", "status", "=", "Overdue"]], "Red"),
	("Open Billing Flags", "Billing Flag", [["Billing Flag", "status", "=", "Open"]], "Orange"),
	("Open Site Issues", "Site Issue", [["Site Issue", "status", "!=", "Closed"]], "Orange"),
	("Overdue PM Tasks", "Preventive Maintenance Task", [["Preventive Maintenance Task", "status", "=", "Overdue"]], "Red"),
	("Compliance Items Pending", "Compliance Calendar Item", [["Compliance Calendar Item", "status", "in", ["Pending", "Prepared", "Rejected"]]], "Orange"),
	("Workers with Incomplete File", "Employee", [["Employee", "status", "=", "Active"], ["Employee", "custom_worker_type", "!=", ""], ["Employee", "custom_file_complete", "=", 0]], "Red"),
	("Broken Payment Promises", "Promise to Pay", [["Promise to Pay", "status", "=", "Broken"]], "Red"),
	("Pending Early Start Approvals", "Early Start Approval", [["Early Start Approval", "workflow_state", "=", "Pending"]], "Orange"),
	("POs Returned with Comments", "Sales Order", [["Sales Order", "custom_po_stage", "=", "Returned with Comments"]], "Orange"),
	("Open Authority Violations", "Authority Violation", [], "Red"),
	("AI Drafts Awaiting Approval", "AI Draft", [["AI Draft", "status", "=", "Draft"]], "Purple"),
]
CH = [("Sheds by Status", "Shed", "status", "Donut"), ("Leads by Source", "Lead", "utm_source", "Bar"), ("Sales Orders by PO Stage", "Sales Order", "custom_po_stage", "Bar"), ("Sheds by Product", "Shed", "product", "Bar"),
	("Invoices by Stuck Reason", "Sales Invoice", "custom_stuck_reason", "Bar"), ("Billing Flags by Type", "Billing Flag", "flag_type", "Pie"), ("Site Issues by Severity", "Site Issue", "severity", "Donut"), ("Quotes by Pricing Band", "Quotation", "custom_pricing_band", "Pie"),
	("Employees by Worker Type", "Employee", "custom_worker_type", "Donut")]

WS = {
	"Management Cockpit": dict(nc=["Live Sheds", "Contracts Ending in 30 Days", "Overdue Invoices", "Open Billing Flags", "Open Authority Violations", "Pending Early Start Approvals"], ch=["Sheds by Status", "Sheds by Product"],
		sc=[("Portfolio Analysis", "Report"), ("Cash Flow Forecast", "Report"), ("Cost of Money", "Report"), ("Shed Profitability", "Report"), ("Geographic Analysis", "Report")]),
	"Sales and CRM": dict(nc=["Open Leads", "Open Quotations", "POs Returned with Comments", "Pending Early Start Approvals"], ch=["Leads by Source", "Sales Orders by PO Stage", "Quotes by Pricing Band"],
		sc=[("Lead", "DocType"), ("Opportunity", "DocType"), ("Quotation", "DocType"), ("Sales Order", "DocType"), ("Rental Costing", "DocType"), ("Reverse Auction", "DocType"), ("Account Plan", "DocType"), ("Handover Pack", "DocType"), ("Early Start Approval", "DocType"),
			("Win Loss Analysis", "Report"), ("Price Realisation", "Report"), ("Price History", "Report"), ("Cross-sell Gaps", "Report"), ("PO Stage Ageing", "Report"), ("PO Consumption", "Report"), ("Auction Analytics", "Report"), ("Customer 360", "Page")]),
	"Billing and Collections": dict(nc=["Draft Invoices to Review", "Overdue Invoices", "Open Billing Flags", "Broken Payment Promises"], ch=["Invoices by Stuck Reason", "Billing Flags by Type"],
		sc=[("Sales Invoice", "DocType"), ("Joint Measurement", "DocType"), ("Billing Flag", "DocType"), ("Promise to Pay", "DocType"), ("Dunning", "DocType"), ("Bank Reconciliation Tool", "DocType"), ("Revenue Treatment Rule", "DocType"),
			("Billing Exceptions", "Report"), ("Billing Reconciliation", "Report"), ("Receivables Ageing by Group", "Report"), ("Call Log", "DocType")]),
	"Operations and Sheds": dict(nc=["Live Sheds", "Contracts Ending in 30 Days", "Open Site Issues", "Overdue PM Tasks"], ch=["Sheds by Status", "Site Issues by Severity"],
		sc=[("Shed", "DocType"), ("Shed Extension", "DocType"), ("Dismantling Plan", "DocType"), ("Material Reconciliation", "DocType"), ("Site Daily Report", "DocType"), ("Site Diary Entry", "DocType"), ("Site Document", "DocType"), ("Site Checklist", "DocType"),
			("Site Issue", "DocType"), ("Site Visit Log", "DocType"), ("Preventive Maintenance Task", "DocType"), ("Gate Pass", "DocType"), ("Shed Closure Review", "DocType"), ("Shed Contract Expiry", "Report"), ("Renewal Metrics", "Report"),
			("Repeat Failure Analysis", "Report"), ("Capacity Planning", "Report")]),
	"Stores and Logistics": dict(nc=["Open Site Issues"], ch=[],
		sc=[("Material Request", "DocType"), ("Stock Entry", "DocType"), ("Transport Trip", "DocType"), ("Warehouse Work Log", "DocType"), ("Material Upkeep Entry", "DocType"), ("Purchase Order", "DocType"), ("Purchase Receipt", "DocType"), ("Quality Inspection", "DocType"),
			("Subcontracting Order", "DocType"), ("Fleet Utilisation", "Report"), ("Idle and Slow Moving Stock", "Report"), ("In Transit Stock", "Report"), ("Transport Rate History", "Report"), ("Warehouse Output", "Report"), ("Job Work Ageing and Challan", "Report"),
			("Upkeep Cost by Material", "Report"), ("Consumption vs Norm", "Report"), ("Spend Analysis", "Report")]),
	"HR and Compliance": dict(nc=["Workers with Incomplete File", "Compliance Items Pending"], ch=["Employees by Worker Type"],
		sc=[("Employee", "DocType"), ("Attendance", "DocType"), ("Attendance Lock", "DocType"), ("Payroll Entry", "DocType"), ("Salary Slip", "DocType"), ("Worker Output Entry", "DocType"), ("Job Opening", "DocType"), ("Expense Claim", "DocType"),
			("Client Compliance Requirement", "DocType"), ("Compliance Calendar Item", "DocType"), ("Worker File Status", "Report"), ("Attendance Reconciliation", "Report"), ("Compliance Rejections", "Report")]),
	"Accounts and Finance": dict(nc=["Open Authority Violations", "Overdue Invoices"], ch=[],
		sc=[("Journal Entry", "DocType"), ("Payment Entry", "DocType"), ("Payment Run", "DocType"), ("Purchase Invoice", "DocType"), ("Month Close", "DocType"), ("Site Cost Allocation", "DocType"), ("Authority Matrix", "DocType"), ("Authority Violation", "DocType"),
			("Internal Audit Sample", "DocType"), ("Forecast Scenario", "DocType"), ("Budget", "DocType"), ("Control Exceptions", "Report"), ("Cost of Money", "Report"), ("Cash Flow Forecast", "Report"), ("Daily Cost Tracker", "Report")]),
}


@step
def dashboards():
	for lbl, dt, flt, color in NC:
		if frappe.db.exists("Number Card", lbl):
			continue
		frappe.get_doc({"doctype": "Number Card", "name": lbl, "label": lbl, "document_type": dt, "function": "Count", "filters_json": json.dumps(flt), "is_public": 1, "show_percentage_stats": 0, "color": color, "module": "Shivji Valji"}).insert(ignore_permissions=True)
	for lbl, dt, fld, typ in CH:
		if frappe.db.exists("Dashboard Chart", lbl):
			continue
		frappe.get_doc({"doctype": "Dashboard Chart", "name": lbl, "chart_name": lbl, "chart_type": "Group By", "document_type": dt, "group_by_type": "Count", "group_by_based_on": fld, "type": typ, "is_public": 1, "filters_json": "[]", "module": "Shivji Valji", "timeseries": 0, "number_of_groups": 10}).insert(ignore_permissions=True)
	for name, spec in WS.items():
		if frappe.db.exists("Workspace", name):
			frappe.delete_doc("Workspace", name, force=1)
		content = [{"id": "h", "type": "header", "data": {"text": f'<span class="h4"><b>{name}</b></span>', "col": 12}}]
		for i, n in enumerate(spec["nc"]):
			content.append({"id": f"n{i}", "type": "number_card", "data": {"number_card_name": n, "col": 3}})
		for i, c in enumerate(spec["ch"]):
			content.append({"id": f"c{i}", "type": "chart", "data": {"chart_name": c, "col": 6}})
		content.append({"id": "sp", "type": "spacer", "data": {"col": 12}})
		for i, (lbl, ty) in enumerate(spec["sc"]):
			content.append({"id": f"s{i}", "type": "shortcut", "data": {"shortcut_name": lbl, "col": 3}})
		shortcuts = []
		for lbl, ty in spec["sc"]:
			if ty == "DocType" and not frappe.db.exists("DocType", lbl): continue
			if ty == "Report" and not frappe.db.exists("Report", lbl): continue
			s = {"label": lbl, "type": ty, "link_to": lbl}
			if ty == "DocType": s["doc_view"] = "List"
			if ty == "Report":
				s["type"] = "Report"; s["is_query_report"] = 1
			if ty == "Page": s["link_to"] = "customer-360"
			shortcuts.append(s)
		frappe.get_doc({"doctype": "Workspace", "name": name, "label": name, "title": name, "module": "Shivji Valji", "public": 1, "content": json.dumps(content), "icon": "building",
			"number_cards": [{"label": n, "number_card_name": n} for n in spec["nc"]], "charts": [{"label": c, "chart_name": c} for c in spec["ch"]], "shortcuts": shortcuts}).insert(ignore_permissions=True)


@step
def switches():
	frappe.db.set_single_value("System Settings", "enable_scheduler", 1) if frappe.get_meta("System Settings").has_field("enable_scheduler") else None
	frappe.db.set_single_value("System Settings", "country", "India")
	# demo users: roles
	role_map = {"sales.owner1@shivji-poc.local": ["Sales Manager", "Sales User", "Billing Checker", "Accounts Manager", "Operations Manager"], "sales.owner2@shivji-poc.local": ["Sales User", "Accounts User", "Billing Executive", "Collections Executive"]}
	for u, roles in role_map.items():
		if frappe.db.exists("User", u):
			d = frappe.get_doc("User", u)
			have = {r.role for r in d.roles}
			for r in roles:
				if r not in have and frappe.db.exists("Role", r):
					d.append("roles", {"role": r})
			d.save(ignore_permissions=True)


def run():
	dashboards()
	switches()
	print("\n".join(f"{n}: {r}" for n, r in RESULTS))
