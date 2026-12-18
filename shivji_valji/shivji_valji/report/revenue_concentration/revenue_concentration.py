import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Rank", "rank", "Int", "", 60], ["Client", "customer", "Link", "Customer", 220], ["Industry", "industry", "Data", "", 150], ["Revenue Billed", "rev", "Currency"], ["Share %", "share", "Percent"], ["Cumulative %", "cum", "Percent"], ["Flag", "flag", "Data", "", 170]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	data = frappe.db.sql("select s.customer, c.industry, sum(s.base_net_total) rev from `tabSales Invoice` s join tabCustomer c on c.name=s.customer where s.docstatus=1 and s.is_return=0 group by s.customer, c.industry order by rev desc", as_dict=1)
	tot = sum(flt(d.rev) for d in data) or 1; cum = 0
	for i, d in enumerate(data, 1):
		cum += flt(d.rev) / tot * 100
		rows.append({"rank": i, "customer": d.customer, "industry": d.industry, "rev": d.rev, "share": flt(d.rev) / tot * 100, "cum": cum, "tot": tot, "flag": "Concentration risk (>15%)" if flt(d.rev) / tot > .15 else "Top-10 account" if i <= 10 else ""})
	ind = {}
	for d in data: ind[d.industry or "Other"] = ind.get(d.industry or "Other", 0) + flt(d.rev)
	top = sorted(ind.items(), key=lambda x: -x[1])[:8]
	chart = {"data": {"labels": [t[0] for t in top], "datasets": [{"name": "Revenue by industry", "values": [t[1] for t in top]}]}, "type": "donut", "colors": PALETTE, "height": 300}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
