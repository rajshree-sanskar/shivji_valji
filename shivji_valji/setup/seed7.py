"""Seed the standard documents that had no records: indents, purchase orders, receipts,
quality inspections, site advances, expense claims and payroll."""
from datetime import timedelta

import frappe
from frappe.utils import add_days, getdate

from shivji_valji.setup.seed_common import CO, R, TODAY, backdate, safe, workflows

YARD = "Yard - SVS"


def wf_trail(doctype, name, steps, start):
	"""Write the approval trail the way a real workflow action does (Comment of type Workflow)."""
	t = frappe.utils.get_datetime(start)
	for i, (state, user) in enumerate(steps):
		t = t + timedelta(minutes=20 + 40 * i)
		c = frappe.get_doc({"doctype": "Comment", "comment_type": "Workflow", "reference_doctype": doctype, "reference_name": name, "content": state, "comment_email": user}).insert(ignore_permissions=True)
		frappe.db.set_value("Comment", c.name, {"owner": user, "creation": t, "modified": t, "comment_by": frappe.db.get_value("User", user, "full_name")}, update_modified=False)


PO_PLAN = [
	# (item, qty, rate, supplier, days_ago, final_state)
	("MAT-BLK-001", 400, 185, "Anand Steel Traders", 70, "Approved"),
	("MAT-BLK-002", 250, 420, "Steel Fabrication Works", 60, "Approved"),
	("MAT-BLK-003", 120, 1650, "Tarpaulin Mills Pvt Ltd", 52, "Approved"),
	("MAT-CON-001", 600, 95, "Bamboo & Timber Traders", 40, "Approved"),
	("MAT-BLK-001", 900, 190, "Anand Steel Traders", 30, "Approved"),
	("MAT-BLK-003", 260, 1700, "Tarpaulin Mills Pvt Ltd", 18, "Approved"),
	("MAT-BLK-002", 150, 430, "Steel Fabrication Works", 9, "Pending Approval"),
	("MAT-CON-001", 300, 98, "Bamboo & Timber Traders", 4, "Draft"),
	("MAT-BLK-001", 1500, 195, "Anand Steel Traders", 2, "Rejected"),
]


def _purchasing():
	from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
	from erpnext.stock.doctype.material_request.material_request import make_purchase_order

	made = {"mr": 0, "po": 0, "pr": 0, "qi": 0}
	done = frappe.db.count("Purchase Order")
	for item, qty, rate, sup, ago, state in PO_PLAN[done:]:
		d = add_days(TODAY, -ago)
		mr = frappe.get_doc({"doctype": "Material Request", "material_request_type": "Purchase", "company": CO, "transaction_date": d, "schedule_date": add_days(d, 7),
			"set_warehouse": YARD, "custom_purchase_override": "Stock at sites is committed to live contracts",
			"items": [{"item_code": item, "qty": qty, "schedule_date": add_days(d, 7), "warehouse": YARD}]})
		mr.insert(ignore_permissions=True); mr.submit(); backdate("Material Request", mr.name, d); made["mr"] += 1
		po = make_purchase_order(mr.name)
		po.supplier = sup; po.transaction_date = d; po.schedule_date = add_days(d, 7)
		for it in po.items:
			it.rate = rate; it.schedule_date = add_days(d, 7)
		po.insert(ignore_permissions=True)
		requester = "admin@shivjivalji.com"
		if state == "Approved":
			po.submit()
			big = po.grand_total > 200000
			trail = [("Pending Approval", requester), ("Approved", "admin@shivjivalji.com" if big else "priya.nair@shivjivalji.com")]
		elif state == "Pending Approval":
			trail = [("Pending Approval", requester)]
		elif state == "Rejected":
			trail = [("Pending Approval", requester), ("Rejected", "admin@shivjivalji.com")]
		else:
			trail = []
		frappe.db.set_value("Purchase Order", po.name, "workflow_state", state, update_modified=False)
		backdate("Purchase Order", po.name, d)
		wf_trail("Purchase Order", po.name, trail, d)
		made["po"] += 1
		frappe.db.commit()
	# receive the older approved orders into the yard
	for po_name, d in frappe.db.sql("""select name, transaction_date from `tabPurchase Order` where docstatus=1 and transaction_date<=%s
			and name not in (select distinct purchase_order from `tabPurchase Receipt Item` where purchase_order is not null)""", add_days(TODAY, -25)):
		po = frappe.get_doc("Purchase Order", po_name); item = po.items[0].item_code
		rd = add_days(d, 8)
		pr = make_purchase_receipt(po.name)
		pr.posting_date = rd; pr.set_posting_time = 1
		needs_qi = frappe.db.get_value("Item", item, "inspection_required_before_purchase")
		pr.insert(ignore_permissions=True)
		if needs_qi:
			qis = {}
			for it in pr.items:
				qi = frappe.get_doc({"doctype": "Quality Inspection", "inspection_type": "Incoming", "reference_type": "Purchase Receipt", "reference_name": pr.name,
					"item_code": it.item_code, "sample_size": min(10, it.qty), "inspected_by": "admin@shivjivalji.com", "report_date": rd, "manual_inspection": 1, "status": "Accepted",
					"remarks": "Gauge, coating and stitching checked against drawing"})
				qi.flags.ignore_mandatory = True
				qi.insert(ignore_permissions=True); qi.submit(); backdate("Quality Inspection", qi.name, rd); made["qi"] += 1
				qis[it.item_code] = qi.name
			pr = frappe.get_doc("Purchase Receipt", pr.name)
			for r in pr.items:
				r.quality_inspection = r.quality_inspection or qis.get(r.item_code)
			pr.save(ignore_permissions=True)
		pr.submit(); backdate("Purchase Receipt", pr.name, rd); made["pr"] += 1
		frappe.db.commit()
	return made


@safe("site advances and expense claims")
def advances_expenses():
	sup = frappe.get_all("Employee", filters={"status": "Active", "custom_worker_type": "Monthly"}, fields=["name", "employee_name"], limit=5)
	sheds = frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, pluck="name", limit=6)
	made = {"adv": 0, "exp": 0}
	for i, e in enumerate(sup[:4]):
		d = add_days(TODAY, -(40 - 9 * i))
		amt = [15000, 25000, 18000, 60000][i]
		a = frappe.get_doc({"doctype": "Employee Advance", "employee": e.name, "company": CO, "posting_date": d, "advance_amount": amt,
			"purpose": f"Site float for {sheds[i % len(sheds)]}: labour tea, local transport and small consumables", "exchange_rate": 1})
		a.insert(ignore_permissions=True)
		state = "Approved" if i < 3 else "Pending Approval"
		if i < 3:
			a.submit()
		frappe.db.set_value("Employee Advance", a.name, "workflow_state", state, update_modified=False)
		backdate("Employee Advance", a.name, d)
		wf_trail("Employee Advance", a.name, [("Pending Approval", "admin@shivjivalji.com")] + ([("Approved", "admin@shivjivalji.com")] if i < 3 else []), d)
		made["adv"] += 1
		frappe.db.commit()
	lines = [("Local Conveyance", 1450), ("Food", 780), ("Site Consumables", 4200), ("Accommodation", 3200), ("Travel", 3900)]
	for i, e in enumerate(sup):
		d = add_days(TODAY, -(30 - 6 * i))
		et, amt = lines[i % len(lines)]
		c = frappe.get_doc({"doctype": "Expense Claim", "employee": e.name, "company": CO, "posting_date": d, "expense_approver": "Administrator",
			"payable_account": "Creditors - SVS", "custom_shed": sheds[i % len(sheds)] if frappe.get_meta("Expense Claim").get_field("custom_shed") else None,
			"expenses": [{"expense_date": d, "expense_type": et, "amount": amt, "sanctioned_amount": amt, "description": f"{et} at {sheds[i % len(sheds)]}"}]})
		c.insert(ignore_permissions=True)
		if i < 4:
			c.approval_status = "Approved"; c.save(ignore_permissions=True); c.submit()
		backdate("Expense Claim", c.name, d)
		made["exp"] += 1
		frappe.db.commit()
	return made


@safe("salary structure assignments and November payslips")
def payroll():
	from hrms.payroll.doctype.salary_structure.salary_structure import make_salary_slip

	if not frappe.db.exists("Holiday List Assignment", {"assigned_to": CO, "docstatus": 1}):
		h = frappe.get_doc({"doctype": "Holiday List Assignment", "applicable_for": "Company", "assigned_to": CO, "holiday_list": "SVS 2026-27", "from_date": "2026-04-01"})
		h.insert(ignore_permissions=True); h.submit()
	base = {"Monthly": ("Monthly Staff", 32000), "Daily Wage": ("Daily Wage Worker", 650), "Output Based": ("Output Based Worker", 9000)}
	made = {"ssa": 0, "slip": 0}
	for e in frappe.get_all("Employee", filters={"status": "Active", "company": CO}, fields=["name", "custom_worker_type", "date_of_joining"]):
		st, amt = base.get(e.custom_worker_type, ("Monthly Staff", 28000))
		frm = max(getdate("2026-04-01"), getdate(e.date_of_joining or "2026-04-01"))
		if not frappe.db.exists("Salary Structure Assignment", {"employee": e.name, "docstatus": 1}):
			a = frappe.get_doc({"doctype": "Salary Structure Assignment", "employee": e.name, "salary_structure": st, "company": CO, "from_date": frm,
				"base": amt + R.choice([0, 500, 1000, 1500]) * (1 if amt > 5000 else 0), "currency": "INR"})
			a.insert(ignore_permissions=True); a.submit()
			frappe.db.set_value("Salary Structure Assignment", a.name, "workflow_state", "Approved", update_modified=False)
			made["ssa"] += 1
		if not frappe.db.exists("Salary Slip", {"employee": e.name, "start_date": "2026-11-01"}):
			s = make_salary_slip(st, employee=e.name)
			s.posting_date = getdate("2026-11-30"); s.start_date = getdate("2026-11-01"); s.end_date = getdate("2026-11-30"); s.payroll_frequency = "Monthly"
			s.insert(ignore_permissions=True); s.submit(); made["slip"] += 1
		frappe.db.commit()
	return made


def run():
	workflows(False)
	try:
		safe("indents, purchase orders, receipts, quality inspections")(_purchasing)()
		if not frappe.db.count("Employee Advance"):
			advances_expenses()
		if not frappe.db.count("Salary Slip"):
			payroll()
	finally:
		workflows(True)
	frappe.clear_cache()
