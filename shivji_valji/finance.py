"""Shed costing, budgets, accruals, month close (R043-R046, R099-R107)."""
import frappe
from shivji_valji.common import default_company
from frappe.utils import add_days, add_months, flt, get_first_day, get_last_day, getdate, nowdate

CO = lambda: default_company()


def abbr():
	return frappe.db.get_value("Company", CO(), "abbr")


# ---------- R052/R100: shed infrastructure ----------
def shed_after_insert(doc, method=None):
	co, ab = CO(), abbr()
	if not frappe.db.exists("Cost Center", f"Sheds - {ab}"):
		frappe.get_doc({"doctype": "Cost Center", "cost_center_name": "Sheds", "company": co, "parent_cost_center": f"{co} - {ab}" if frappe.db.exists("Cost Center", f"{co} - {ab}") else frappe.db.get_value("Cost Center", {"company": co, "is_group": 1, "parent_cost_center": ""}, "name"), "is_group": 1}).insert(ignore_permissions=True)
	cc_name = f"{doc.name} - {ab}"
	if not frappe.db.exists("Cost Center", cc_name):
		frappe.get_doc({"doctype": "Cost Center", "cost_center_name": doc.name, "company": co, "parent_cost_center": f"Sheds - {ab}", "is_group": 0}).insert(ignore_permissions=True)
	if not frappe.db.exists("Warehouse", f"Site {doc.name} - {ab}"):
		parent = f"Sites - {ab}"
		if not frappe.db.exists("Warehouse", parent):
			frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Sites", "company": co, "is_group": 1, "parent_warehouse": f"All Warehouses - {ab}"}).insert(ignore_permissions=True)
		frappe.get_doc({"doctype": "Warehouse", "warehouse_name": f"Site {doc.name}", "company": co, "parent_warehouse": parent}).insert(ignore_permissions=True)
	doc.db_set({"cost_center": cc_name, "warehouse": f"Site {doc.name} - {ab}"})
	create_budget(doc)


def create_budget(shed):
	"""R102: budget per shed from the quote's cost breakdown."""
	rc = None
	if shed.sales_order:
		q = frappe.db.get_value("Sales Order Item", {"parent": shed.sales_order}, "prevdoc_docname")
		if q:
			rc = frappe.db.get_value("Quotation", q, "custom_rental_costing")
	if not rc:
		rc = frappe.db.get_value("Rental Costing", {"customer": shed.customer, "product": shed.product}, "name")
	if not rc:
		return
	r = frappe.get_doc("Rental Costing", rc)
	months = max((getdate(shed.end_date) - getdate(shed.start_date)).days / 30.0, 1)
	ab = abbr()
	lines = {"Site Labour Cost": flt(r.labour) + flt(r.mob_demob), "Freight and Forwarding Charges": flt(r.transport), "Site Consumables": flt(r.consumables), "Site Overheads": flt(r.site_overhead_monthly) * months}
	fy = frappe.db.get_value("Fiscal Year", {"year_start_date": ["<=", shed.start_date], "year_end_date": [">=", shed.start_date]}, "name") or frappe.db.get_value("Fiscal Year", {}, "name")
	for acc, amt in lines.items():
		account = f"{acc} - {ab}"
		if not amt or not frappe.db.exists("Account", account):
			continue
		try:
			frappe.get_doc({"doctype": "Budget", "budget_against": "Cost Center", "company": CO(), "cost_center": shed.cost_center, "from_fiscal_year": fy, "to_fiscal_year": fy, "account": account, "budget_amount": amt,
				"applicable_on_booking_actual_expenses": 1, "action_if_annual_budget_exceeded": "Warn", "action_if_accumulated_monthly_budget_exceeded": "Warn",
				"distribute_equally": 1, "distribution_frequency": "Monthly"}).insert(ignore_permissions=True)
		except Exception:
			frappe.log_error(title="Budget create failed " + shed.name)
	shed.db_set("budget_created", 1)


def shed_cost_summary(shed):
	cc = frappe.db.get_value("Shed", shed, "cost_center")
	if not cc:
		return {"cost": 0, "revenue": 0, "budget": 0}
	gl = frappe.db.sql("""select a.root_type, sum(g.debit-g.credit) v from `tabGL Entry` g join `tabAccount` a on a.name=g.account
		where g.cost_center=%s and g.is_cancelled=0 group by a.root_type""", cc, as_dict=1)
	m = {r.root_type: flt(r.v) for r in gl}
	budget = frappe.db.sql("select sum(budget_amount) from `tabBudget` where cost_center=%s and docstatus<2", cc)[0][0]
	billed = frappe.db.sql("select coalesce(sum(base_net_total),0) from `tabSales Invoice` where custom_shed=%s and docstatus=1", shed)[0][0]
	return {"cost": m.get("Expense", 0), "revenue": flt(billed) or -m.get("Income", 0), "budget": flt(budget)}


def shed_refresh_financials(doc, method=None):
	s = shed_cost_summary(doc.name)
	doc.revenue_to_date = s["revenue"] or doc.revenue_to_date
	if s["cost"]:
		doc.cost_to_date = s["cost"]


def refresh_all_sheds():
	"""Daily: recompute revenue/cost/margin on every live shed."""
	for n in frappe.get_all("Shed", filters={"status": ["!=", "Closed"]}, pluck="name"):
		d = frappe.get_doc("Shed", n)
		d.save(ignore_permissions=True)


def apply_cost_center(doc, method=None):
	"""R100: cost centre is taken from the shed on the transaction - never chosen manually."""
	shed = doc.get("custom_shed")
	if not shed:
		return
	cc = frappe.db.get_value("Shed", shed, "cost_center")
	if not cc:
		return
	if doc.doctype == "Journal Entry":
		for a in doc.accounts:
			if frappe.db.get_value("Account", a.account, "root_type") in ("Expense", "Income"):
				a.cost_center = cc
		return
	doc.cost_center = cc
	for it in doc.get("items") or []:
		it.cost_center = cc
	for e in doc.get("expenses") or []:
		e.cost_center = cc
	if doc.doctype == "Stock Entry":
		for it in doc.items:
			it.cost_center = cc


def je_auto_remark(doc, method=None):
	"""R103: references filled automatically, not typed narrations."""
	if doc.user_remark:
		return
	refs = [f"{a.reference_type} {a.reference_name}" for a in doc.accounts if a.get("reference_type") and a.get("reference_name")]
	parties = {a.party for a in doc.accounts if a.get("party")}
	doc.user_remark = f"{doc.voucher_type}" + (f" | {', '.join(sorted(parties))}" if parties else "") + (f" | against {', '.join(sorted(set(refs)))}" if refs else "") + f" | auto-generated {doc.posting_date}"


# ---------- R045: unbilled revenue accrual ----------
def post_unbilled_accrual(for_date=None):
	"""Month-end: accrue rent for live sheds not yet billed for the month; auto-reverse on day 1 of next month."""
	end = getdate(for_date or get_last_day(nowdate()))
	start = get_first_day(end)
	ab, co = abbr(), CO()
	dr, cr = f"Unbilled Revenue - {ab}", f"Rental Income - {ab}"
	if not (frappe.db.exists("Account", dr) and frappe.db.exists("Account", cr)):
		frappe.throw("Create accounts 'Unbilled Revenue' and 'Rental Income' first")
	if frappe.db.exists("Journal Entry", {"user_remark": ["like", f"Unbilled revenue accrual {end}%"], "docstatus": 1}):
		return "exists"
	accs, total = [], 0
	for s in frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]], "start_date": ["<=", end], "end_date": [">=", start]}, fields=["name", "monthly_revenue", "cost_center", "start_date", "end_date"]):
		days = (min(getdate(s.end_date), end) - max(getdate(s.start_date), start)).days + 1
		expected = flt(s.monthly_revenue) * days / 30.0
		billed = flt(frappe.db.sql("select sum(base_net_total) from `tabSales Invoice` where custom_shed=%s and docstatus=1 and custom_charge_type='Rent' and custom_bill_from<=%s and custom_bill_to>=%s", (s.name, end, start))[0][0])
		unbilled = round(expected - billed, 2)
		if unbilled > 1:
			accs += [{"account": dr, "debit_in_account_currency": unbilled, "cost_center": s.cost_center}, {"account": cr, "credit_in_account_currency": unbilled, "cost_center": s.cost_center}]
			total += unbilled
	if not total:
		return "nothing to accrue"
	je = frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": co, "posting_date": end, "accounts": accs, "user_remark": f"Unbilled revenue accrual {end} (auto)"})
	je.insert(ignore_permissions=True)
	je.submit()
	from erpnext.accounts.doctype.journal_entry.journal_entry import make_reverse_journal_entry

	rev = make_reverse_journal_entry(je.name)
	rev.posting_date = add_days(end, 1)
	rev.user_remark = f"Auto-reversal of unbilled revenue accrual {end}"
	rev.insert(ignore_permissions=True)
	rev.submit()
	return je.name


def month_end_jobs():
	"""Daily job: on the last day of a month post accruals; on the 1st create the month-close checklist."""
	today = getdate(nowdate())
	if today == get_last_day(today):
		post_unbilled_accrual(today)
	if today.day == 1:
		create_month_close(add_months(today, -1))


MC_TASKS = [("Post unbilled revenue accrual & reversal", "Finance Controller", 2), ("Process deferred revenue accounting", "Accounts Manager", 3), ("Reconcile bank statements", "Accounts Manager", 4),
	("Billed vs expected billing reconciliation", "Billing Executive", 4), ("Inter-company recharges & reconciliation", "Finance Controller", 5), ("Post payroll & labour allocation", "HR Manager", 5),
	("GST (GSTR-1 / 3B), TDS & PF/ESIC filings", "Compliance Officer", 7), ("Review shed budget vs actual & overruns", "Operations Manager", 7), ("Management MIS review", "Director", 10)]


def create_month_close(period_date):
	period = getdate(period_date).strftime("%Y-%m")
	if frappe.db.exists("Month Close", period):
		return
	mc = frappe.get_doc({"doctype": "Month Close", "period": period, "company": CO()})
	for t, role, d in MC_TASKS:
		users = frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent")
		mc.append("tasks", {"task": t, "deadline_day": d, "owner_user": next((u for u in users if u not in ("Administrator", "Guest")), "Administrator")})
	mc.insert(ignore_permissions=True)
	return mc.name


# ---------- R107 cost of money ----------
def cost_of_money_rows():
	rate = flt(frappe.db.get_single_value("Shivji Valji Settings", "cost_of_money_pct")) / 100
	idle = flt(frappe.db.sql("select sum(stock_value) from `tabBin` b join `tabWarehouse` w on w.name=b.warehouse where w.warehouse_name like 'Yard%%' or w.name like 'Stores%%'")[0][0])
	jw = flt(frappe.db.sql("select sum(stock_value) from `tabBin` b join `tabWarehouse` w on w.name=b.warehouse where w.name like '%%Job Work%%'")[0][0])
	ar = flt(frappe.db.sql("select sum(outstanding_amount) from `tabSales Invoice` where docstatus=1 and outstanding_amount>0 and due_date<%s", nowdate())[0][0])
	return [{"bucket": "Idle stock (yard / stores)", "value": idle, "annual_cost": idle * rate, "monthly_cost": idle * rate / 12},
		{"bucket": "Material with job workers", "value": jw, "annual_cost": jw * rate, "monthly_cost": jw * rate / 12},
		{"bucket": "Overdue receivables", "value": ar, "annual_cost": ar * rate, "monthly_cost": ar * rate / 12}]
