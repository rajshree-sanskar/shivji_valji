import frappe
from frappe.utils import flt


def execute(filters=None):
	columns = [
		{"label": "Client", "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 190},
		{"label": "Industry", "fieldname": "industry", "fieldtype": "Data", "width": 120},
		{"label": "Tier", "fieldname": "tier", "fieldtype": "Data", "width": 110},
		{"label": "Plants", "fieldname": "plants", "fieldtype": "Int", "width": 70},
		{"label": "Open Leads", "fieldname": "leads", "fieldtype": "Int", "width": 90},
		{"label": "Open Quotes", "fieldname": "quotes", "fieldtype": "Int", "width": 100},
		{"label": "Sales Orders", "fieldname": "sos", "fieldtype": "Int", "width": 100},
		{"label": "Live Sheds", "fieldname": "sheds", "fieldtype": "Int", "width": 90},
		{"label": "Live Area (sq ft)", "fieldname": "area", "fieldtype": "Float", "width": 120},
		{"label": "Monthly Rental", "fieldname": "rental", "fieldtype": "Currency", "width": 130},
		{"label": "Ending <=60d", "fieldname": "expiring", "fieldtype": "Int", "width": 100},
		{"label": "Billed", "fieldname": "billed", "fieldtype": "Currency", "width": 120},
		{"label": "Outstanding", "fieldname": "outstanding", "fieldtype": "Currency", "width": 120},
		{"label": "Repairs Logged", "fieldname": "repairs", "fieldtype": "Int", "width": 110},
	]
	cf = {"name": filters["customer"]} if filters and filters.get("customer") else {}
	rows = []
	for c in frappe.get_all("Customer", filters=cf, fields=["name", "industry", "custom_account_tier"]):
		n = c.name
		live = frappe.get_all("Shed", filters={"customer": n, "status": ["in", ["Live", "Extension"]]},
			fields=["area_sqft", "monthly_revenue", "days_to_end", "name"])
		si = frappe.get_all("Sales Invoice", filters={"customer": n, "docstatus": 1}, fields=["grand_total", "outstanding_amount"])
		rep = frappe.db.count("Shed Repair", {"parent": ["in", [s.name for s in live] or [""]]})
		rows.append({
			"customer": n, "industry": c.industry, "tier": c.custom_account_tier,
			"plants": frappe.db.count("Client Plant", {"customer": n}),
			"leads": frappe.db.count("Lead", {"company_name": n, "status": ["not in", ["Converted", "Do Not Contact"]]}),
			"quotes": frappe.db.count("Quotation", {"party_name": n, "docstatus": ["<", 2], "status": ["in", ["Draft", "Open"]]}),
			"sos": frappe.db.count("Sales Order", {"customer": n, "docstatus": 1}),
			"sheds": len(live), "area": sum(flt(s.area_sqft) for s in live),
			"rental": sum(flt(s.monthly_revenue) for s in live),
			"expiring": sum(1 for s in live if s.days_to_end is not None and s.days_to_end <= 60),
			"billed": sum(flt(i.grand_total) for i in si), "outstanding": sum(flt(i.outstanding_amount) for i in si),
			"repairs": rep,
		})
	return columns, rows


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
