"""Structured desk sidebar for the Shivji Valji module."""
import frappe

from shivji_valji.setup.config_c import WS

SECTIONS = [  # (workspace, section icon, extra links [(type, name)])
	("Management Cockpit", "gauge", []),
	("Sales and CRM", "handshake", [("DocType", "Customer"), ("DocType", "Client Plant"), ("DocType", "Contact"), ("DocType", "Lead Tier Rule"), ("DocType", "Target Cluster")]),
	("Billing and Collections", "receipt", [("DocType", "Billing Milestone"), ("DocType", "Payment Entry")]),
	("Operations and Sheds", "warehouse", [("DocType", "Site Daily Checklist")]),
	("Stores and Logistics", "truck", [("DocType", "Item"), ("DocType", "Warehouse")]),
	("HR and Compliance", "users", [("DocType", "Compliance Calendar Item")]),
	("Accounts and Finance", "landmark", [("DocType", "Cost Center"), ("DocType", "Account")]),
]
SETUP = ["Shivji Valji Settings", "Costing Benchmark", "MIS Target", "Expense Policy"]


def run():
	frappe.flags.in_migrate = True
	exists = lambda t, n: frappe.db.exists({"DocType": "DocType", "Report": "Report", "Page": "Page", "Workspace": "Workspace"}[t], n)
	items = [{"type": "Link", "label": "Home", "link_type": "Workspace", "link_to": "Shivji Valji", "icon": "house", "child": 0, "collapsible": 1, "indent": 0},
		{"type": "Link", "label": "Customer 360", "link_type": "Page", "link_to": "customer-360", "icon": "id-card", "child": 0, "collapsible": 1, "indent": 0}]
	seen = {"Shivji Valji"}
	for ws, icon, extra in SECTIONS:
		items.append({"type": "Section Break", "label": ws, "icon": icon, "collapsible": 1, "keep_closed": 0 if ws == "Management Cockpit" else 1, "indent": 0, "child": 0})
		items.append({"type": "Link", "label": "Overview", "link_type": "Workspace", "link_to": ws, "icon": "layout-dashboard", "child": 1, "collapsible": 1, "indent": 0})
		docs = [(t, n) for n, t in WS[ws]["sc"] if t in ("DocType", "Page")] + extra
		reps = [("Report", n) for n, t in WS[ws]["sc"] if t == "Report"]
		for t, n in docs + reps:
			if t == "Page":
				continue
			if (ws, t, n) in seen or not exists(t, n):
				continue
			if t == "DocType" and not frappe.get_meta(n).issingle and frappe.db.count(n) == 0:
				continue
			seen.add((ws, t, n))
			items.append({"type": "Link", "label": n, "link_type": t, "link_to": n, "icon": "chart-column" if t == "Report" else "", "child": 1, "collapsible": 1, "indent": 0})
	from shivji_valji.setup.config_g import WSX
	for ws, sp in WSX.items():
		if not frappe.db.exists("Workspace", ws):
			continue
		items.append({"type": "Section Break", "label": ws, "icon": sp["icon"], "collapsible": 1, "keep_closed": 1, "indent": 0, "child": 0})
		items.append({"type": "Link", "label": "Overview", "link_type": "Workspace", "link_to": ws, "icon": "layout-dashboard", "child": 1, "collapsible": 1, "indent": 0})
		for s in frappe.get_doc("Workspace", ws).shortcuts:
			items.append({"type": "Link", "label": s.label, "link_type": "Report" if s.type == "Report" else "DocType", "link_to": s.link_to, "icon": "chart-column" if s.type == "Report" else "", "child": 1, "collapsible": 1, "indent": 0})
	items.append({"type": "Section Break", "label": "Setup and Control", "icon": "settings", "collapsible": 1, "keep_closed": 1, "indent": 0, "child": 0})
	for n in SETUP:
		if exists("DocType", n):
			items.append({"type": "Link", "label": n, "link_type": "DocType", "link_to": n, "child": 1, "collapsible": 1, "indent": 0})
	if frappe.db.exists("Sidebar", "Shivji Valji"):
		frappe.db.delete("Sidebar Item", {"parent": "Shivji Valji"}); frappe.db.delete("Sidebar", {"name": "Shivji Valji"})
	frappe.get_doc({"doctype": "Sidebar", "title": "Shivji Valji", "module": "Shivji Valji", "app": "shivji_valji", "header_icon": "building", "standard": 0, "items": items}).insert(ignore_permissions=True)
	frappe.db.commit(); frappe.clear_cache()
	print(len(items), "items")
