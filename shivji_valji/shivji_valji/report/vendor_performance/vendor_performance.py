import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Vendor", "supplier", "Link", "Supplier", 220], ["Bills", "n", "Int"], ["Spend", "spend", "Currency"], ["Avg Bill", "avg", "Currency"], ["Outstanding", "out", "Currency"], ["Avg Days to Pay", "dpo", "Int"], ["Share of Spend %", "share", "Percent"], ["Note", "note", "Data", "", 200]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	data = frappe.db.sql("select supplier, count(*) n, sum(base_net_total) spend, sum(outstanding_amount) outst from `tabPurchase Invoice` where docstatus=1 group by supplier order by spend desc", as_dict=1)
	tot = sum(flt(d.spend) for d in data) or 1
	for d in data:
		pay = frappe.db.sql("select avg(datediff(pe.posting_date, pi.posting_date)) from `tabPayment Entry Reference` r join `tabPayment Entry` pe on pe.name=r.parent join `tabPurchase Invoice` pi on pi.name=r.reference_name where r.reference_doctype='Purchase Invoice' and r.reference_name in (select name from `tabPurchase Invoice` where supplier=%s) and pe.docstatus=1", d.supplier)[0][0]
		d["out"] = flt(d.outst); d["avg"] = flt(d.spend) / d.n; d["dpo"] = int(pay or 0); d["share"] = flt(d.spend) / tot * 100; d["tot"] = tot
		d["note"] = "Single-vendor dependence" if d["share"] > 40 else "Overdue payables" if flt(d.out) > flt(d.spend) * .5 else "Healthy"
		rows.append(d)
	chart = {"data": {"labels": [r["supplier"][:22] for r in rows], "datasets": [{"name": "Spend", "values": [flt(r["spend"]) for r in rows]}]}, "type": "donut", "colors": PALETTE, "height": 280}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
