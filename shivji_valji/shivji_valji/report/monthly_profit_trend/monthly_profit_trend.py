import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Month", "month", "Data", "", 100], ["Rent Billed", "rev", "Currency"], ["Collections", "col", "Currency"], ["Vendor Bills", "pur", "Currency"], ["Site Labour", "lab", "Currency"], ["Operating Margin", "margin", "Currency"], ["Margin %", "mp", "Percent"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for k in range(9):
		ms = get_first_day(add_months(nowdate(), -8 + k)); me = get_last_day(ms)
		g = lambda q: flt(frappe.db.sql(q, (ms, me))[0][0])
		rev = g("select sum(base_net_total) from `tabSales Invoice` where docstatus=1 and is_return=0 and posting_date between %s and %s")
		col = g("select sum(paid_amount) from `tabPayment Entry` where docstatus=1 and payment_type='Receive' and posting_date between %s and %s")
		pur = g("select sum(base_net_total) from `tabPurchase Invoice` where docstatus=1 and posting_date between %s and %s")
		lab = g("select sum(a.debit) from `tabJournal Entry Account` a join `tabJournal Entry` j on j.name=a.parent where j.docstatus=1 and a.account like 'Site Labour Cost%%' and j.posting_date between %s and %s")
		m = rev - pur - lab
		rows.append({"month": ms.strftime("%b %Y"), "rev": rev, "col": col, "pur": pur, "lab": lab, "margin": m, "mp": m / rev * 100 if rev else 0})
	chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [{"name": "Rent billed", "values": [r["rev"] for r in rows]}, {"name": "Collections", "values": [r["col"] for r in rows]}, {"name": "Costs", "values": [r["pur"] + r["lab"] for r in rows]}]}, "type": "line", "colors": ["#f7931e", "#27ae60", "#c73a28"], "height": 320, "lineOptions": {"regionFill": 1}}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
