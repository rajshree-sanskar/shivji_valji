"""Project costing in the standard Costing tab: cost lines sit there, every cost is a document tagged to the Project."""
import random
from datetime import datetime, timedelta

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.utils import add_days, date_diff, flt, getdate, nowdate

from shivji_valji.projects import CAT, actuals, progress
from shivji_valji.setup.seed_common import CO

R = random.Random(1712)
TODAY = getdate(nowdate())


def layout():
	"""Move the cost lines into the standard Costing tab and drop the separate tab."""
	if frappe.db.exists("Custom Field", "Project-custom_cost_tab"):
		frappe.delete_doc("Custom Field", "Project-custom_cost_tab", force=1)
	create_custom_fields({"Project": [
		dict(fieldname="custom_cost_sec", label="Estimated vs Actual by Cost Head", fieldtype="Section Break", insert_after="cost_center"),
		dict(fieldname="custom_progress_pct", label="Progress % (time)", fieldtype="Percent", read_only=1, insert_after="custom_cost_sec"),
		dict(fieldname="custom_cost_cb", fieldtype="Column Break", insert_after="custom_progress_pct"),
		dict(fieldname="custom_budget_to_date", label="Budget to Date", fieldtype="Currency", read_only=1, insert_after="custom_cost_cb"),
		dict(fieldname="custom_cost_cb2", fieldtype="Column Break", insert_after="custom_budget_to_date"),
		dict(fieldname="custom_actual_total", label="Actual to Date", fieldtype="Currency", read_only=1, insert_after="custom_cost_cb2"),
		dict(fieldname="custom_est_total", label="Estimated Cost", fieldtype="Currency", read_only=1, hidden=1, insert_after="custom_actual_total"),
		dict(fieldname="custom_lines_sec", fieldtype="Section Break", insert_after="custom_est_total"),
		dict(fieldname="custom_cost_lines", label="Cost Lines", fieldtype="Table", options="Project Cost Line", insert_after="custom_lines_sec"),
		dict(fieldname="custom_txn_sec", label="Transactions behind the Actuals", fieldtype="Section Break", insert_after="custom_cost_lines"),
		dict(fieldname="custom_txn", label="Transactions", fieldtype="HTML", insert_after="custom_txn_sec"),
	]}, update=True)
	# the estimate is the total of the cost lines
	make_property_setter("Project", "estimated_costing", "read_only", 1, "Check")
	frappe.db.commit()
	frappe.clear_cache()


def masters():
	if not frappe.db.exists("Activity Cost", {"activity_type": "Execution", "employee": ["is", "not set"]}):
		frappe.get_doc({"doctype": "Activity Cost", "activity_type": "Execution", "costing_rate": 75, "billing_rate": 0, "title": "Execution (site supervision)"}).insert(ignore_permissions=True)
	frappe.db.commit()


def tag_existing():
	"""Tag the documents already raised for a shed to that shed's project."""
	pj = {p.custom_shed: p.name for p in frappe.get_all("Project", filters={"custom_shed": ["is", "set"]}, fields=["name", "custom_shed"])}
	n = {"pi": 0, "ec": 0, "so": 0, "si": 0}
	for r in frappe.get_all("Purchase Invoice", filters={"custom_shed": ["in", list(pj)], "docstatus": 1}, fields=["name", "custom_shed"]):
		p = pj[r.custom_shed]
		frappe.db.set_value("Purchase Invoice", r.name, "project", p, update_modified=False)
		frappe.db.sql("update `tabPurchase Invoice Item` set project=%s where parent=%s", (p, r.name))
		frappe.db.sql("update `tabGL Entry` set project=%s where voucher_type='Purchase Invoice' and voucher_no=%s", (p, r.name))
		n["pi"] += 1
	if frappe.get_meta("Expense Claim").has_field("custom_shed"):
		for r in frappe.get_all("Expense Claim", filters={"custom_shed": ["in", list(pj)], "docstatus": 1}, fields=["name", "custom_shed"]):
			p = pj[r.custom_shed]
			frappe.db.set_value("Expense Claim", r.name, "project", p, update_modified=False)
			frappe.db.sql("update `tabExpense Claim Detail` set project=%s where parent=%s", (p, r.name))
			frappe.db.sql("update `tabGL Entry` set project=%s where voucher_type='Expense Claim' and voucher_no=%s", (p, r.name))
			n["ec"] += 1
	for s, p in pj.items():
		so = frappe.db.get_value("Shed", s, "sales_order")
		if so and frappe.db.get_value("Sales Order", so, "docstatus") == 1:
			frappe.db.set_value("Sales Order", so, "project", p, update_modified=False)
			n["so"] += 1
		for si in frappe.get_all("Sales Invoice", filters={"custom_shed": s, "docstatus": 1}, pluck="name"):
			frappe.db.set_value("Sales Invoice", si, "project", p, update_modified=False)
			frappe.db.sql("update `tabGL Entry` set project=%s where voucher_type='Sales Invoice' and voucher_no=%s", (p, si))
			n["si"] += 1
	frappe.db.commit()
	return n


# ---------------------------------------------------------------- new transactions
BILL = {
	"Transport": ("Mahalaxmi Transport Co", "SVC-TRN-001", "Freight and Forwarding Charges - SVS"),
	"Equipment Hire": ("Ganesh Crane Hire Services", "SVC-EQP-001", "Equipment Hire - SVS"),
	"Material": ("Tarpaulin Mills Pvt Ltd", "MAT-CON-001", "Site Consumables - SVS"),
}
# expense types with the most each claim may carry under the site expense policy (Expense Policy master)
CLAIMS = [("Travel", 4500), ("Local Conveyance", 1800), ("Accommodation", 3200), ("Food", 700)]
_used = set()


def _dates(proj, n):
	s, e = getdate(proj.expected_start_date), add_days(TODAY, -1)
	span = max(date_diff(e, s), n)
	return [add_days(s, int(span * (i + 1) / (n + 1))) for i in range(n)]


def _bill(proj, head, amount, d, k, qty=1, note=""):
	sup, item, acct = BILL[head]
	tpl = frappe.get_doc("Purchase Invoice", "PINV-26-00065")
	pi = frappe.copy_doc(tpl)
	pi.supplier = sup
	pi.set_posting_time = 1
	pi.posting_date = pi.bill_date = d
	pi.bill_no = f"{head[:3].upper()}/{proj.name}/{k}"
	pi.custom_shed = proj.custom_shed
	pi.project = proj.name
	pi.payment_terms_template = None
	pi.set("payment_schedule", [])
	pi.due_date = add_days(d, 30)
	pi.remarks = note
	it = pi.items[0]
	it.item_code, it.qty, it.rate, it.expense_account, it.cost_center, it.project = item, qty, round(amount / qty, 2), acct, proj.cost_center, proj.name
	it.item_name = frappe.db.get_value("Item", item, "item_name")
	it.description = it.item_name
	it.uom = it.stock_uom = frappe.db.get_value("Item", item, "stock_uom") or "Nos"
	for f in ("purchase_order", "po_detail", "purchase_receipt", "pr_detail"):
		it.set(f, None)
	pi.insert(ignore_permissions=True)
	pi.submit()
	return pi.name


def _timesheets(proj, hours):
	sup = frappe.get_all("Employee", filters={"status": "Active", "company": CO, "custom_worker_type": "Monthly"}, pluck="name")
	made, left, k = [], hours, 0
	days = []
	for w in range(0, max(1, int(hours // 40) + 1)):
		days.append(_dates(proj, max(1, int(hours // 40) + 1))[w])
	for d0 in days:
		if left <= 0:
			break
		emp = None
		for e in sup[k % len(sup):] + sup[: k % len(sup)]:
			if all((e, add_days(d0, i)) not in _used for i in range(5)):
				emp = e
				break
		k += 1
		if not emp:
			continue
		logs = []
		for i in range(5):
			if left <= 0:
				break
			h = min(8, left)
			left -= h
			day = add_days(d0, i)
			_used.add((emp, day))
			logs.append({"activity_type": "Execution", "from_time": datetime.combine(getdate(day), datetime.min.time()) + timedelta(hours=9), "hours": h, "project": proj.name, "description": f"Site supervision, {proj.custom_shed}"})
		ts = frappe.get_doc({"doctype": "Timesheet", "company": CO, "employee": emp, "time_logs": logs})
		ts.insert(ignore_permissions=True)
		ts.submit()
		made.append(ts.name)
	return made


def _claim(proj, amount, d, i):
	emps = frappe.get_all("Employee", filters={"status": "Active", "company": CO, "custom_worker_type": "Monthly"}, pluck="name")
	et, cap = CLAIMS[i % len(CLAIMS)]
	amount = min(amount, cap)
	c = frappe.get_doc({"doctype": "Expense Claim", "employee": emps[i % len(emps)], "company": CO, "posting_date": d, "expense_approver": "Administrator",
		"payable_account": "Creditors - SVS", "custom_shed": proj.custom_shed, "project": proj.name,
		"expenses": [{"expense_date": d, "expense_type": et, "amount": amount, "sanctioned_amount": amount, "description": f"{et}, {proj.custom_shed}", "project": proj.name, "cost_center": proj.cost_center}]})
	c.insert(ignore_permissions=True)
	c.approval_status = "Approved"
	c.save(ignore_permissions=True)
	c.submit()
	return c.name


def transact(only=None, min_supervision_hours=24):
	"""For each project, bring every head to a realistic level against its budget to date with dated documents."""
	out = {}
	for emp, ft in frappe.db.sql("select t.employee, d.from_time from `tabTimesheet Detail` d join tabTimesheet t on t.name=d.parent where t.docstatus<2"):
		_used.add((emp, getdate(ft)))
	for pn in frappe.get_all("Project", filters={"custom_shed": ["is", "set"]}, pluck="name", order_by="name"):
		if only and pn not in only:
			continue
		proj = frappe.get_doc("Project", pn)
		p = progress(proj)
		if p <= 0:
			continue
		made = []
		for l in proj.custom_cost_lines:
			target = flt(l.est_amount) * p * R.uniform(0.8, 1.25)
			cur = actuals(proj.custom_shed, l.cost_head)[1]
			gap = target - cur
			if l.cost_head == "Labour":
				hrs = max(min_supervision_hours if not frappe.db.exists("Timesheet Detail", {"project": pn, "docstatus": 1}) else 0, gap / 75 if gap > 0 else 0)
				if hrs > 0:
					made += _timesheets(proj, round(hrs))
				continue
			if gap < 300:
				continue
			if l.cost_head == "Site Expenses":
				n = max(1, min(4, -(-int(gap) // 1800)))
				for i, d in enumerate(_dates(proj, n)):
					made.append(_claim(proj, round(gap / n), d, i))
				continue
			n = max(1, min(3, round(gap / max(flt(l.est_rate), 1))))
			for i, d in enumerate(_dates(proj, n)):
				amt = gap / n
				qty = max(1, round(amt / 180)) if l.cost_head == "Material" else 1
				made.append(_bill(proj, l.cost_head, amt, d, i + 1, qty, f"{l.cost_head} for {proj.custom_shed}"))
		frappe.db.commit()
		out[pn] = made
	return out


def normalise_bills():
	"""Labour and transport bills were lump sums (qty 1). Show them as man-days and trips at a realistic unit rate; the amount is unchanged."""
	n = 0
	for r in frappe.db.sql("""select i.name, i.base_net_amount amt, a.custom_cost_category cat from `tabPurchase Invoice Item` i join `tabPurchase Invoice` p on p.name=i.parent
			join tabAccount a on a.name=i.expense_account where p.docstatus=1 and i.project is not null and i.qty=1 and a.custom_cost_category in ('Labour','Transport')""", as_dict=1):
		unit = R.choice([620, 640, 650, 660, 680]) if r.cat == "Labour" else R.choice([3500, 4800, 6000, 7500, 9000])
		qty = max(1, round(flt(r.amt) / unit))
		frappe.db.sql("update `tabPurchase Invoice Item` set qty=%s, stock_qty=%s, rate=%s, base_rate=%s, price_list_rate=%s where name=%s", (qty, qty, flt(r.amt) / qty, flt(r.amt) / qty, flt(r.amt) / qty, r.name))
		n += 1
	frappe.db.commit()
	return n


def recalibrate(skip=("PROJ-0021",)):
	"""Estimates are inputs made before the job. Re-derive them from what the documents now show, so most heads sit near budget and a few run over."""
	for pn in frappe.get_all("Project", filters={"custom_shed": ["is", "set"]}, pluck="name", order_by="name"):
		if pn in skip:
			continue
		proj = frappe.get_doc("Project", pn)
		p = max(progress(proj), 0.05)
		for l in proj.custom_cost_lines:
			q, a, _ = actuals(proj.custom_shed, l.cost_head)
			if not (q and a):
				continue
			drift = R.choice([R.uniform(0.85, 1.2)] * 5 + [R.uniform(0.6, 0.75)])  # about one head in six runs well over
			l.est_qty = max(1, round(q / p / drift))
			l.est_rate = round(flt(a) / flt(q) * R.uniform(0.92, 1.08), 1)
		proj.flags.ignore_mandatory = True
		proj.save(ignore_permissions=True)
	frappe.db.commit()


def refresh_all_projects():
	for pn in frappe.get_all("Project", filters={"custom_shed": ["is", "set"]}, pluck="name"):
		d = frappe.get_doc("Project", pn)
		d.flags.ignore_mandatory = True
		d.save(ignore_permissions=True)
	frappe.db.commit()


def run():
	layout()
	masters()
	print("TAGGED", tag_existing())
	res = transact()
	print("DOCS", {k: len(v) for k, v in res.items()})
	refresh_all_projects()
