import frappe
from frappe.utils import flt, getdate, nowdate

from shivji_valji.report_utils import beautify, cols

SPEC = [["Sales Order", "so", "Link", "Sales Order", 150], ["Client", "customer", "Link", "Customer", 170], ["Milestone", "milestone", "Data", "", 140],
	["Trigger", "trigger", "Data", "", 70], ["Due Date", "due", "Date"], ["Period From", "pf", "Date"], ["Period To", "pt", "Date"], ["Days", "days", "Int"],
	["% of Contract", "pct", "Percent"], ["Amount", "amount", "Currency"], ["Invoice", "inv", "Link", "Sales Invoice", 130], ["Status", "status", "Data", "", 140]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	cond, args = "", []
	if filters.sales_order:
		cond += " and so.name=%s"; args.append(filters.sales_order)
	if filters.customer:
		cond += " and so.customer=%s"; args.append(filters.customer)
	rows = frappe.db.sql(f"""select so.name so, so.customer, m.idx, m.milestone, m.trigger_type `trigger`, m.due_date due, m.period_from pf, m.period_to pt,
		case when m.period_from is not null then datediff(m.period_to, m.period_from)+1 end days, m.percent pct, m.amount, m.sales_invoice inv, m.status, so.net_total base
		from `tabBilling Milestone` m join `tabSales Order` so on so.name=m.parent and m.parenttype='Sales Order'
		where so.docstatus<2 {cond} order by so.name, m.idx""", args, as_dict=1)
	today = getdate(nowdate())
	months = {}
	for r in rows:
		if r.due and not r.inv and getdate(r.due) >= today:
			k = getdate(r.due).strftime("%b %y"); months[k] = months.get(k, 0) + flt(r.amount)
	chart = {"data": {"labels": list(months)[:12], "datasets": [{"name": "Scheduled billing", "values": [round(v) for v in list(months.values())[:12]]}]}, "type": "bar", "height": 260}
	summary = [{"label": "Scheduled (not yet invoiced)", "value": sum(flt(r.amount) for r in rows if not r.inv), "datatype": "Currency"},
		{"label": "Invoiced", "value": sum(flt(r.amount) for r in rows if r.inv), "datatype": "Currency"},
		{"label": "Milestones", "value": len(rows), "datatype": "Int"}]
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
