"""Estimated vs actual cost per shed project, head by head.

Each Project carries cost lines (head, unit, estimated qty x rate). Actuals come from the documents tagged to the Project
(Purchase Invoice lines, Timesheets, Expense Claims), which are also what the standard Costing tab adds up. See SRC below.
Progress = days elapsed / planned project days. Budget to date = estimate x progress.
"""
import frappe
from frappe.utils import date_diff, flt, getdate, nowdate

UNITS = {"Labour": "Man-days", "Transport": "Trips", "Material": "Nos", "Equipment Hire": "Hire bills", "Site Expenses": "Claims"}
CAT = {"Labour": "Labour", "Transport": "Transport", "Material": "Material", "Equipment Hire": "Equipment Hire", "Site Expenses": "Expense"}


def progress(doc):
	s, e = doc.expected_start_date, doc.expected_end_date
	if not s or not e:
		return 0
	total = max(date_diff(e, s), 1)
	return max(0.0, min(1.0, date_diff(min(getdate(nowdate()), getdate(e)), s) / total))


SRC = {
	"Labour": "Man-days: quantity on labour-contractor bills (Purchase Invoice lines on Labour accounts) + supervision Timesheet hours / 8. Amount: those bills + Timesheet cost, all tagged to this project.",
	"Transport": "Trips: quantity on transport bills (Purchase Invoice lines on Transport accounts) tagged to this project. Amount: those bills.",
	"Material": "Qty and amount: consumables bought for the site (Purchase Invoice lines on Material accounts) tagged to this project.",
	"Equipment Hire": "Bills: equipment-hire Purchase Invoices tagged to this project. Amount: their line amounts (Equipment Hire accounts).",
	"Site Expenses": "Claims: submitted Expense Claims tagged to this project. Amount: sanctioned claim amounts + site-overhead bills (Purchase Invoice lines on Expense accounts).",
}


def _bills(project, head):
	"""(bills, qty, amount) of submitted purchase-invoice lines tagged to the project on this head's accounts."""
	r = frappe.db.sql("""select count(distinct p.name), sum(i.qty), sum(i.base_net_amount) from `tabPurchase Invoice Item` i
		join `tabPurchase Invoice` p on p.name=i.parent join tabAccount a on a.name=i.expense_account
		where i.project=%s and p.docstatus=1 and a.custom_cost_category=%s""", (project, CAT[head]))[0]
	return flt(r[0]), flt(r[1]), flt(r[2])


def _timesheets(project):
	r = frappe.db.sql("select sum(hours), sum(base_costing_amount) from `tabTimesheet Detail` where project=%s and docstatus=1", project)[0]
	return flt(r[0]), flt(r[1])


def _claims(project):
	r = frappe.db.sql("select count(distinct parent), sum(sanctioned_amount) from `tabExpense Claim Detail` where project=%s and docstatus=1", project)[0]
	return flt(r[0]), flt(r[1])


def actuals(shed, head, since=None):
	"""Return (qty, amount, source) for one cost head of one shed, from the documents tagged to the shed's project."""
	project = frappe.db.get_value("Project", {"custom_shed": shed}, "name")
	if not project:
		return 0, 0, SRC[head]
	bills, bqty, bamt = _bills(project, head)
	if head == "Labour":
		hrs, cost = _timesheets(project)
		return bqty + hrs / 8, bamt + cost, SRC[head]
	if head == "Transport":
		return bqty, bamt, SRC[head]
	if head == "Material":
		return bqty, bamt, SRC[head]
	if head == "Equipment Hire":
		return bills, bamt, SRC[head]
	n, amt = _claims(project)
	return n + bills, bamt + amt, SRC[head]


@frappe.whitelist()
def cost_transactions(project):
	"""Every document behind the actuals of a project: date, head, document, party / note, qty, amount."""
	frappe.has_permission("Project", "read", project, throw=True)
	rows = []
	for h in CAT:
		for r in frappe.db.sql("""select p.posting_date d, p.name doc, p.supplier party, i.item_name note, i.qty, i.base_net_amount amt
				from `tabPurchase Invoice Item` i join `tabPurchase Invoice` p on p.name=i.parent join tabAccount a on a.name=i.expense_account
				where i.project=%s and p.docstatus=1 and a.custom_cost_category=%s""", (project, CAT[h]), as_dict=1):
			rows.append(dict(r, head=h, dt="Purchase Invoice"))
	for r in frappe.db.sql("""select date(d.from_time) d, t.name doc, t.employee_name party, d.activity_type note, d.hours qty, d.base_costing_amount amt
			from `tabTimesheet Detail` d join tabTimesheet t on t.name=d.parent where d.project=%s and d.docstatus=1""", project, as_dict=1):
		rows.append(dict(r, head="Labour", dt="Timesheet", note=f"Site supervision, {flt(r.qty):g} h"))
	for r in frappe.db.sql("""select c.posting_date d, c.name doc, c.employee_name party, d.expense_type note, 1 qty, d.sanctioned_amount amt
			from `tabExpense Claim Detail` d join `tabExpense Claim` c on c.name=d.parent where d.project=%s and d.docstatus=1""", project, as_dict=1):
		rows.append(dict(r, head="Site Expenses", dt="Expense Claim"))
	rows.sort(key=lambda r: (str(r["d"]), r["doc"]), reverse=True)
	return rows


def refresh(doc, method=None):
	"""Project validate: recompute every cost line, and the standard costing totals from the tagged documents."""
	if not doc.is_new():
		doc.update_costing()
	if not doc.get("custom_cost_lines"):
		return
	p = progress(doc)
	doc.custom_progress_pct = round(p * 100, 1)
	est_t = act_t = bud_t = 0
	for l in doc.custom_cost_lines:
		l.uom = l.uom or UNITS.get(l.cost_head)
		l.est_amount = flt(l.est_qty) * flt(l.est_rate)
		if doc.get("custom_shed"):
			l.actual_qty, l.actual_amount, l.source = actuals(doc.custom_shed, l.cost_head)
		l.actual_rate = flt(l.actual_amount) / flt(l.actual_qty) if flt(l.actual_qty) else 0
		l.budget_qty_to_date = round(flt(l.est_qty) * p, 2)
		l.budget_to_date = flt(l.est_amount) * p
		l.variance = flt(l.actual_amount) - flt(l.budget_to_date)
		l.variance_pct = l.variance / l.budget_to_date * 100 if l.budget_to_date else 0
		l.forecast = flt(l.actual_amount) / p if p else 0
		est_t += l.est_amount; act_t += flt(l.actual_amount); bud_t += l.budget_to_date
	doc.custom_est_total, doc.custom_actual_total, doc.custom_budget_to_date = est_t, act_t, bud_t
	doc.estimated_costing = est_t


@frappe.whitelist()
def refresh_project(name):
	d = frappe.get_doc("Project", name)
	d.save()
	return d.custom_actual_total


def refresh_all():
	"""Daily: keep actuals current on open shed projects."""
	for n in frappe.get_all("Project", filters={"status": "Open", "custom_shed": ["is", "set"]}, pluck="name"):
		try:
			frappe.get_doc("Project", n).save(ignore_permissions=True)
		except Exception:
			frappe.log_error(title=f"Project cost refresh failed {n}")
