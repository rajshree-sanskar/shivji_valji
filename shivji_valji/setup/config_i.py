"""Consolidate to one workspace per business area, add Gantt/Map/Kanban/Calendar/Dashboard shortcuts, rebuild sidebar."""
import json
from urllib.parse import quote

import frappe

MERGE = {"Operations and Sheds": ["Site Delivery", "Safety and Quality"], "Stores and Logistics": ["Inventory and Material Yard"], "HR and Compliance": ["Compliance and Statutory"],
	"Sales and CRM": ["Market Intelligence"], "Accounts and Finance": ["Procurement and Vendors"]}
ORDER = ["Management Cockpit", "Rental Performance", "Sales and CRM", "Billing and Collections", "Operations and Sheds", "Stores and Logistics", "HR and Compliance", "Accounts and Finance"]
U = lambda dt, tail="": "/desk/" + frappe.scrub(dt).replace("_", "-") + tail
VIEWS = {  # workspace -> list of (type, label, link/url)
	"Management Cockpit": [("Dashboard", "Rental Business", None), ("Dashboard", "Collections and Cash", None), ("Dashboard", "Site Operations and Safety", None)],
	"Rental Performance": [("Dashboard", "Rental Business", None), ("URL", "Shed Gantt (contract timeline)", U("Shed", "/view/gantt")), ("URL", "Shed Map", U("Shed", "/view/map")), ("URL", "Shed Lifecycle Board", U("Shed", "/view/kanban/" + quote("Shed Lifecycle")))],
	"Sales and CRM": [("Dashboard", "Sales and Market", None), ("URL", "Lead Pipeline Board", U("Lead", "/view/kanban/" + quote("Lead Pipeline"))), ("URL", "SO Stage Board", U("Sales Order", "/view/kanban/" + quote("SO Stage Board")))],
	"Billing and Collections": [("Dashboard", "Collections and Cash", None)],
	"Operations and Sheds": [("Dashboard", "Site Operations and Safety", None), ("URL", "Site Issue Board", U("Site Issue", "/view/kanban/" + quote("Site Issue Board"))), ("URL", "PM Task Board", U("Preventive Maintenance Task", "/view/kanban/" + quote("PM Task Board"))),
		("URL", "PM Calendar", U("Preventive Maintenance Task", "/view/calendar/" + quote("Preventive Maintenance Task"))), ("URL", "Dismantling Board", U("Dismantling Plan", "/view/kanban/" + quote("Dismantling Board"))), ("URL", "Dismantling Gantt", U("Dismantling Plan", "/view/gantt"))],
	"Stores and Logistics": [("URL", "Transport Calendar", U("Transport Trip", "/view/calendar/" + quote("Transport Trip")))],
	"HR and Compliance": [("URL", "Compliance Board", U("Compliance Calendar Item", "/view/kanban/" + quote("Compliance Board"))), ("URL", "Compliance Calendar", U("Compliance Calendar Item", "/view/calendar/" + quote("Compliance Calendar Item")))],
	"Accounts and Finance": [],
}
COLOR = {"Management Cockpit": "orange", "Rental Performance": "orange", "Sales and CRM": "blue", "Billing and Collections": "red", "Operations and Sheds": "green", "Stores and Logistics": "yellow", "HR and Compliance": "purple", "Accounts and Finance": "cyan"}


def build(ws):
	d = frappe.get_doc("Workspace", ws)
	for child in MERGE.get(ws, []):
		if not frappe.db.exists("Workspace", child):
			continue
		c = frappe.get_doc("Workspace", child)
		have = {s.link_to for s in d.shortcuts}
		for s in c.shortcuts:
			if s.link_to not in have:
				d.append("shortcuts", {"label": s.label, "type": s.type, "link_to": s.link_to, "doc_view": s.doc_view, "color": s.color}); have.add(s.link_to)
		have = {x.number_card_name for x in d.number_cards}
		for n in c.number_cards:
			if n.number_card_name not in have and len(have) < 6:
				d.append("number_cards", {"label": n.label, "number_card_name": n.number_card_name}); have.add(n.number_card_name)
		have = {x.chart_name for x in d.charts}
		for n in c.charts:
			if n.chart_name not in have and len(have) < 5:
				d.append("charts", {"label": n.label, "chart_name": n.chart_name}); have.add(n.chart_name)
	have = {s.label for s in d.shortcuts}
	for ty, lbl, url in VIEWS.get(ws, []):
		if lbl in have:
			continue
		row = {"label": lbl, "type": ty, "color": COLOR[ws]}
		if ty == "Dashboard":
			row["link_to"] = lbl
		else:
			row["url"] = url
		d.append("shortcuts", row)
	order = {"Dashboard": 0, "URL": 1, "DocType": 2, "Page": 3, "Report": 4}
	d.shortcuts = sorted(d.shortcuts, key=lambda s: order.get(s.type, 5))
	nc = [x.number_card_name for x in d.number_cards]; ch = [x.chart_name for x in d.charts]
	blurb = {"Management Cockpit": "Portfolio, cash and control at a glance", "Rental Performance": "Utilisation, yield, backlog and renewal risk", "Sales and CRM": "Enquiry to PO - funnel, win/loss and market",
		"Billing and Collections": "Bill right, collect on time", "Operations and Sheds": "Sites, safety, maintenance and closure", "Stores and Logistics": "Reusable material yard, transit and job work",
		"HR and Compliance": "Workforce files, attendance and client compliance", "Accounts and Finance": "Vendors, budgets, cost control and month-end"}[ws]
	content = [{"id": "h", "type": "header", "data": {"text": f'<span class="h3"><b>{ws}</b></span> <span class="text-muted"> - {blurb}</span>', "col": 12}}]
	for i, n in enumerate(nc):
		content.append({"id": f"n{i}", "type": "number_card", "data": {"number_card_name": n, "col": 4 if len(nc) in (3, 6) else 3}})
	for i, c in enumerate(ch):
		content.append({"id": f"c{i}", "type": "chart", "data": {"chart_name": c, "col": 6}})
	content.append({"id": "h2", "type": "header", "data": {"text": '<span class="h5"><b>Dashboards, views, reports &amp; records</b></span>', "col": 12}})
	for i, s in enumerate(d.shortcuts):
		content.append({"id": f"s{i}", "type": "shortcut", "data": {"shortcut_name": s.label, "col": 3}})
	d.content = json.dumps(content)
	d.save(ignore_permissions=True)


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
			elif s.type == "URL":
				r.update(link_type="URL", url=s.url, icon="kanban" if "kanban" in s.url else "calendar" if "calendar" in s.url else "map-pin" if "map" in s.url else "gantt-chart")
			elif s.type == "Report":
				r.update(link_type="Report", link_to=s.link_to, icon="bar-chart-3")
			else:
				r.update(link_type=s.type, link_to=s.link_to)
			items.append(r)
	items.append({"type": "Section Break", "label": "Setup and Control", "icon": "settings", "collapsible": 1, "keep_closed": 1, "indent": 0, "child": 0})
	for n in ["Shivji Valji Settings", "Authority Matrix", "Expense Policy", "Lead Tier Rule", "Revenue Treatment Rule"]:
		if frappe.db.exists("DocType", n):
			items.append({"type": "Link", "label": n, "link_type": "DocType", "link_to": n, "child": 1, "collapsible": 1, "indent": 0})
	frappe.db.delete("Sidebar Item", {"parent": "Shivji Valji"}); frappe.db.delete("Sidebar", {"name": "Shivji Valji"})
	frappe.get_doc({"doctype": "Sidebar", "title": "Shivji Valji", "module": "Shivji Valji", "app": "shivji_valji", "header_icon": "building", "standard": 0, "items": items}).insert(ignore_permissions=True)
	return len(items)


def run():
	for ws in ORDER:
		build(ws)
	for child in sum(MERGE.values(), []):
		if frappe.db.exists("Workspace", child):
			frappe.delete_doc("Workspace", child, force=1)
	frappe.db.commit()
	n = sidebar(); frappe.db.commit(); frappe.clear_cache()
	print("workspaces:", frappe.get_all("Workspace", filters={"module": "Shivji Valji"}, pluck="name"), "sidebar items", n)
