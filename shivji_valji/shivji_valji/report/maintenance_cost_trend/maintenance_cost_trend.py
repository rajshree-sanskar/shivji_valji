import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Month", "month", "Data", "", 100], ["Repairs", "rep", "Currency"], ["Upkeep", "upk", "Currency"], ["Total Maintenance", "tot", "Currency"], ["Rent Billed", "rev", "Currency"], ["Maintenance % of Rent", "pct", "Percent"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for k in range(8):
		ms = get_first_day(add_months(nowdate(), -7 + k)); me = get_last_day(ms)
		rp = flt(frappe.db.sql("select sum(labour_cost+material_cost) from `tabShed Repair` where repair_date between %s and %s", (ms, me))[0][0])
		up = flt(frappe.db.sql("select sum(cost) from `tabMaterial Upkeep Entry` where entry_date between %s and %s", (ms, me))[0][0])
		rv = flt(frappe.db.sql("select sum(base_net_total) from `tabSales Invoice` where docstatus=1 and is_return=0 and posting_date between %s and %s", (ms, me))[0][0])
		rows.append({"month": ms.strftime("%b %Y"), "rep": rp, "upk": up, "tot": rp + up, "rev": rv, "pct": (rp + up) / rv * 100 if rv else 0})
	chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [{"name": "Repairs", "values": [r["rep"] for r in rows]}, {"name": "Upkeep", "values": [r["upk"] for r in rows]}]}, "type": "bar", "colors": ["#c73a28", "#f7931e"], "height": 300, "barOptions": {"stacked": 1}}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
