import frappe
from frappe.utils import date_diff, flt, getdate, nowdate


def execute(filters=None):
	columns = [
		{"label": "Shed", "fieldname": "name", "fieldtype": "Link", "options": "Shed", "width": 110},
		{"label": "Tag", "fieldname": "shed_name", "fieldtype": "Data", "width": 170},
		{"label": "Client", "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 170},
		{"label": "Plant", "fieldname": "plant", "fieldtype": "Link", "options": "Client Plant", "width": 110},
		{"label": "Type", "fieldname": "product", "fieldtype": "Link", "options": "Item", "width": 160},
		{"label": "Area (sq ft)", "fieldname": "area_sqft", "fieldtype": "Float", "width": 100},
		{"label": "End Date", "fieldname": "end_date", "fieldtype": "Date", "width": 100},
		{"label": "Days Left", "fieldname": "days_left", "fieldtype": "Int", "width": 80},
		{"label": "Alert Band", "fieldname": "band", "fieldtype": "Data", "width": 110},
		{"label": "Decision", "fieldname": "decision", "fieldtype": "Data", "width": 90},
		{"label": "Monthly Revenue at Risk", "fieldname": "monthly_revenue", "fieldtype": "Currency", "width": 150},
		{"label": "Owner", "fieldname": "owner_user", "fieldtype": "Link", "options": "User", "width": 150},
	]
	rows = frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]},
		fields=["name", "shed_name", "customer", "plant", "product", "area_sqft", "end_date", "decision", "monthly_revenue", "owner_user"],
		order_by="end_date asc")
	for r in rows:
		r.days_left = date_diff(getdate(r.end_date), getdate(nowdate()))
		r.band = "Overdue" if r.days_left < 0 else "0-15 days" if r.days_left <= 15 else "16-30 days" if r.days_left <= 30 else "31-60 days" if r.days_left <= 60 else "60+ days"
	if filters and filters.get("within_days"):
		rows = [r for r in rows if r.days_left <= int(filters["within_days"])]
	at_risk = sum(flt(r.monthly_revenue) for r in rows if r.days_left <= 60)
	chart = {"data": {"labels": ["Overdue", "0-15 days", "16-30 days", "31-60 days", "60+ days"],
		"datasets": [{"name": "Sheds", "values": [sum(1 for r in rows if r.band == b) for b in ["Overdue", "0-15 days", "16-30 days", "31-60 days", "60+ days"]]}]}, "type": "bar"}
	summary = [{"label": "Monthly revenue expiring within 60 days", "value": at_risk, "datatype": "Currency", "indicator": "Red"},
		{"label": "Live sheds", "value": len(rows), "datatype": "Int", "indicator": "Blue"}]
	return columns, rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
