"""Control Room: a desktop app (own icon, own sidebar, own workspace) that shows every Shivji Valji area in one place."""
import json

import frappe

from shivji_valji.setup.config_i import ORDER
from shivji_valji.setup.config_j import GROUPS as AREAS, ok

APP, NAME, ROLE, USER = "shivji_valji", "User Desk", "User Desk", "admin@shivjivalji.com"
OLD = {"name": "Admin Desk", "role": "Admin Desk"}
CARDS = ["My Open Tasks", "Due Today", "Delayed", "Done This Week"]
TASKS = [("Report", "My Work"), ("Report", "Team Work"), ("DocType", "ToDo"), ("DocType", "Task Hand-off Settings")]
SETUP = [("DocType", "Shivji Valji Settings"), ("DocType", "Authority Matrix"), ("DocType", "Expense Policy"), ("DocType", "Lead Tier Rule"), ("DocType", "Revenue Treatment Rule"),
	("DocType", "Cost Band Settings"), ("DocType", "Payment Terms Template")]
EXTRA = {"Accounts and Finance": [("Report", "TDS Reconciliation"), ("Report", "Deferred Revenue and Expense")],
	"Operations and Sheds": [("Report", "Project KPI Tracker")]}


def sections():
	"""User Desk keeps only the task area in its sidebar; the eleven agreed areas are on System Highlights."""
	return [("My Tasks", [(t, n, n) for t, n in TASKS if frappe.db.exists("DocType" if t == "DocType" else "Report", n)])]


def remove_old():
	n, r = OLD["name"], OLD["role"]
	frappe.db.delete("Sidebar Item", {"parent": n}); frappe.db.delete("Sidebar", {"name": n})
	for w in (n, DEMO, "Demo Reports", "Solution Walkthrough"):
		if frappe.db.exists("Workspace", w):
			frappe.delete_doc("Workspace", w, force=1, ignore_permissions=True)
	frappe.db.delete("Custom DocPerm", {"role": r})
	frappe.db.delete("Has Role", {"role": r})
	if frappe.db.exists("Role", r):
		frappe.delete_doc("Role", r, force=1, ignore_permissions=True)
	if frappe.db.exists("Module Def", n):
		frappe.delete_doc("Module Def", n, force=1, ignore_permissions=True)


DEMO = "System Highlights"
# (module, functionality, what to demonstrate, [(type, name)])
POINTS = [
	("Project Costing", "Estimated vs Actual Cost", "Cost head-wise budget vs actual cost, quantity, rate, consumption percentage and variance", [("Report", "Estimated vs Actual Cost"), ("DocType", "Project")]),
	("Project Costing", "Operational KPI Tracking", "Budgeted vs actual man-days, vehicle trips, material consumption and execution progress", [("Report", "Project KPI Tracker"), ("Report", "Consumption vs Norm"), ("Report", "Labour Productivity")]),
	("Rental Management", "Rental Yield by Product", "Calculation logic for rental realization, average rate per sq. ft., cost recovery and profitability across multiple deployments", [("Report", "Rental Yield by Product"), ("Report", "Shed Profitability")]),
	("Rental Management", "Fleet & Material Utilization", "Separate utilization calculation methodology for serialized reusable and bulk reusable materials", [("Report", "Fleet Utilisation"), ("Report", "Material Utilisation")]),
	("Inventory", "Material Reconciliation", "Automatic reconciliation of material issued, returned, consumed, damaged/lost and balance at client site based on stock transactions", [("DocType", "Material Reconciliation"), ("DocType", "Dismantling Plan"), ("Report", "In Transit Stock")]),
	("Accounts", "Deferred Revenue Recognition", "Contract period-wise revenue recognition, advance billing and partial-month revenue calculation", [("Report", "Deferred Revenue and Expense"), ("DocType", "Revenue Treatment Rule"), ("Report", "Revenue Mix and Value-added Services")]),
	("Billing", "Automated Contract Billing Schedule", "Milestone-based billing followed by recurring monthly invoices, automatic invoice generation and due dates", [("Report", "Contract Billing Schedule"), ("DocType", "Sales Order"), ("Report", "Billing Exceptions")]),
	("Cost Estimation", "Historical Cost-Based Suggestions", "Historical project actual costs, area-wise costing slabs and suggested rates during new quotation preparation", [("Report", "Cost Benchmark by Area Band"), ("DocType", "Cost Band Settings"), ("DocType", "Rental Costing")]),
	("Accounts", "TDS Reconciliation", "TDS reconciliation report based on agreed business rules", [("Report", "TDS Reconciliation"), ("Report", "TDS Computation Summary"), ("Report", "Tax Withholding Details")]),
	("Workflow Automation", "End-to-End Transaction Workflow", "Client PO > Sales Order > Approval > Advance Invoice > Payment Receipt > Payment Approval > Material Planning > Dispatch", [("DocType", "Task Hand-off Settings"), ("DocType", "Sales Order"), ("DocType", "Payment Entry"), ("DocType", "Handover Pack")]),
	("Task Management", "User-Specific Pending Task Dashboard", "Automatic task assignment, pending action bucket, task aging and notifications based on workflow stages", [("Report", "My Work"), ("Report", "Team Work"), ("DocType", "ToDo")]),
]
CSS = """.dr{color:#1f2328;font-size:13px}.dr .hd{display:flex;align-items:flex-end;justify-content:space-between;margin:2px 0 16px;padding-bottom:12px;border-bottom:1px solid #e5e7eb}
.dr .hd h3{margin:0;font-size:22px;font-weight:700}.dr .hd span{color:#6b7280;font-size:12.5px}
.dr .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.dr .c{border:1px solid #e5e7eb;border-radius:12px;padding:16px 16px 14px;background:#fff;display:flex;flex-direction:column;transition:border-color .15s,box-shadow .15s}
.dr .c:hover{border-color:#f7931e;box-shadow:0 4px 14px rgba(247,147,30,.12)}
.dr .t{display:flex;align-items:center;gap:10px;margin-bottom:8px}.dr .nb{flex:none;width:28px;height:28px;border-radius:50%;background:#fff3e3;color:#c26a00;font-weight:700;font-size:13px;display:flex;align-items:center;justify-content:center}
.dr .ti{font-weight:700;font-size:14.5px;line-height:1.25}.dr .mo{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#8a8f98;margin-top:1px}
.dr .d{color:#4b5059;line-height:1.55;margin:2px 0 12px;flex:1}
.dr .ac{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px}
.dr a.p{display:inline-block;padding:6px 14px;border-radius:8px;background:#f7931e;color:#fff;font-weight:600;font-size:12.5px;text-decoration:none}.dr a.p:hover{background:#e0820f}
.dr a.s{color:#5c636e;text-decoration:none;font-size:12.5px}.dr a.s:hover{color:#c26a00;text-decoration:underline}
@media(max-width:760px){.dr .grid{grid-template-columns:1fr}}"""


def route(t, n):
	return "/desk/query-report/" + n.replace(" ", "%20") if t == "Report" else "/desk/" + frappe.scrub(n).replace("_", "-")


def demo_page():
	"""One screen carrying every report and screen from the agreed demo list, in the agreed order."""
	for old in (DEMO, "Demo Reports", "Solution Walkthrough"):
		if frappe.db.exists("Workspace", old):
			frappe.delete_doc("Workspace", old, force=1, ignore_permissions=True)
		if frappe.db.exists("Custom HTML Block", old):
			frappe.delete_doc("Custom HTML Block", old, force=1, ignore_permissions=True)
	cards = ""
	for i, (mod, fn, what, items) in enumerate(POINTS, 1):
		ok_items = [(t, n) for t, n in items if frappe.db.exists("DocType" if t == "DocType" else "Report", n)]
		if not ok_items:
			continue
		first, rest = ok_items[0], ok_items[1:]
		label = "Open report" if first[0] == "Report" else "Open"
		more = "".join(f'<a class="s" href="{route(t, n)}">{n} &rarr;</a>' for t, n in rest)
		cards += (f'<div class="c"><div class="t"><div class="nb">{i}</div><div><div class="ti">{fn}</div><div class="mo">{mod}</div></div></div>'
			f'<div class="d">{what.replace(">", "&rarr;")}</div><div class="ac"><a class="p" href="{route(*first)}">{label}</a>{more}</div></div>')
	html = f'<div class="dr"><div class="hd"><h3>System Highlights</h3></div><div class="grid">{cards}</div></div>'
	frappe.get_doc({"doctype": "Custom HTML Block", "name": DEMO, "private": 0, "html": html, "style": CSS}).insert(ignore_permissions=True)
	ws = frappe.new_doc("Workspace")
	ws.update({"label": DEMO, "title": DEMO, "name": DEMO, "module": NAME, "public": 1, "is_hidden": 0, "icon": "list-checks", "description": "", "sequence_id": 51})
	ws.append("roles", {"role": ROLE})
	ws.append("custom_blocks", {"custom_block_name": DEMO, "label": DEMO})
	ws.content = json.dumps([{"id": "d", "type": "custom_block", "data": {"custom_block_name": DEMO, "col": 12}}])
	ws.insert(ignore_permissions=True)


def run():
	frappe.flags.in_migrate = True
	remove_old()
	if not frappe.db.exists("Role", ROLE):
		frappe.get_doc({"doctype": "Role", "role_name": ROLE, "desk_access": 1}).insert(ignore_permissions=True)
	if frappe.db.exists("User", USER):
		u = frappe.get_doc("User", USER)
		if ROLE not in [r.role for r in u.roles]:
			u.append("roles", {"role": ROLE}); u.save(ignore_permissions=True)
	if not frappe.db.exists("Module Def", NAME):
		frappe.get_doc({"doctype": "Module Def", "module_name": NAME, "app_name": APP}).insert(ignore_permissions=True)
	groups = sections()
	demo_page()

	if frappe.db.exists("Workspace", NAME):
		frappe.delete_doc("Workspace", NAME, force=1, ignore_permissions=True)
	src = frappe.get_doc("Workspace", "Management Cockpit")
	ws = frappe.new_doc("Workspace")
	ws.update({"label": NAME, "title": NAME, "name": NAME, "module": NAME, "public": 1, "is_hidden": 0, "icon": "layout-dashboard", "description": "", "sequence_id": 50})
	ws.append("roles", {"role": ROLE})
	cards = [c for c in CARDS if frappe.db.exists("Number Card", c)] + [x.number_card_name for x in src.number_cards if x.number_card_name not in CARDS]
	for c in cards:
		ws.append("number_cards", {"number_card_name": c, "label": c})
	charts = [x.chart_name for x in src.charts][:4]
	for c in charts:
		ws.append("charts", {"chart_name": c, "label": c})
	content = [{"id": "h", "type": "header", "data": {"text": f'<span class="h3"><b>{NAME}</b></span>', "col": 12}}]
	for i, c in enumerate(cards):
		content.append({"id": f"n{i}", "type": "number_card", "data": {"number_card_name": c, "col": 3}})
	for i, c in enumerate(charts):
		content.append({"id": f"c{i}", "type": "chart", "data": {"chart_name": c, "col": 6}})
	content.append({"id": "sp", "type": "spacer", "data": {"col": 12}})
	for title, rows in groups:
		ws.append("links", {"type": "Card Break", "label": title})
		for t, link, label in rows:
			r = {"type": "Link", "label": label, "link_type": t, "link_to": link, "link_count": 0, "onboard": 0}
			if t == "Report":
				r["is_query_report"] = 1; r["report_ref_doctype"] = frappe.db.get_value("Report", link, "ref_doctype")
			ws.append("links", r)
	for i, (title, _r) in enumerate(groups):
		content.append({"id": f"k{i}", "type": "card", "data": {"card_name": title, "col": 4}})
	ws.content = json.dumps(content)
	ws.insert(ignore_permissions=True)

	items = [{"type": "Link", "label": "Home", "link_type": "Workspace", "link_to": NAME, "icon": "house", "child": 0, "collapsible": 1, "indent": 0},
		{"type": "Link", "label": DEMO, "link_type": "Workspace", "link_to": DEMO, "icon": "list-checks", "child": 0, "collapsible": 1, "indent": 0},
		{"type": "Link", "label": "Customer 360", "link_type": "Page", "link_to": "customer-360", "icon": "id-card", "child": 0, "collapsible": 1, "indent": 0}]
	for title, rows in groups:
		items.append({"type": "Section Break", "label": title, "icon": "folder", "collapsible": 1, "keep_closed": 0 if title == "My Tasks" else 1, "indent": 0, "child": 0})
		for t, link, label in rows:
			items.append({"type": "Link", "label": label, "link_type": t, "link_to": link, "icon": "bar-chart-3" if t == "Report" else "", "child": 1, "collapsible": 1, "indent": 0})
	frappe.db.delete("Sidebar Item", {"parent": NAME}); frappe.db.delete("Sidebar", {"name": NAME})
	frappe.get_doc({"doctype": "Sidebar", "title": NAME, "module": NAME, "app": APP, "header_icon": "layout-dashboard", "standard": 0, "items": items}).insert(ignore_permissions=True)
	frappe.db.commit()
	return {"sections": [(t, len(r)) for t, r in groups], "links": sum(len(r) for _, r in groups), "cards": len(cards), "charts": charts}
