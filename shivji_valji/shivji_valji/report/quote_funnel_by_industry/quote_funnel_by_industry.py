import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Industry", "industry", "Data", "", 200], ["Quotes", "q", "Int"], ["Quoted Value", "val", "Currency"], ["Won", "won", "Int"], ["Lost", "lost", "Int"], ["Open", "open", "Int"], ["Win Rate %", "wr", "Percent"], ["Avg Quote Size", "avg", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.db.sql("""select coalesce(c.industry,'Other') industry, count(*) q, sum(q.base_grand_total) val, sum(q.status='Ordered') won, sum(q.status='Lost') lost, sum(q.status in ('Open','Partially Ordered')) open
		from tabQuotation q left join tabCustomer c on c.name=q.party_name where q.docstatus=1 group by 1 order by val desc""", as_dict=1):
		dec = flt(r.won) + flt(r.lost)
		r["wr"] = flt(r.won) / dec * 100 if dec else 0
		r["avg"] = flt(r.val) / r.q if r.q else 0
		rows.append(r)
	chart = {"data": {"labels": [r["industry"][:18] for r in rows], "datasets": [{"name": "Won", "values": [int(r["won"] or 0) for r in rows]}, {"name": "Lost", "values": [int(r["lost"] or 0) for r in rows]}, {"name": "Open", "values": [int(r["open"] or 0) for r in rows]}]}, "type": "bar", "colors": ["#27ae60", "#c73a28", "#f7931e"], "height": 300, "barOptions": {"stacked": 1}}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
