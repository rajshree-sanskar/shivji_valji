import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Client", "customer", "Link", "Customer", 200], ["Items", "n", "Int"], ["Accepted", "ok", "Int"], ["Pending", "pend", "Int"], ["Rejected", "rej", "Int"], ["Overdue", "late", "Int"], ["Acceptance %", "acc", "Percent"], ["Risk", "risk", "Data", "", 140]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.db.sql("""select customer, count(*) n, sum(status='Accepted') ok, sum(status in ('Pending','Prepared','Checked','Submitted')) pend, sum(status='Rejected') rej,
		sum(status not in ('Accepted','Submitted') and due_date<curdate()) late from `tabCompliance Calendar Item` where ifnull(customer,'')!='' group by customer""", as_dict=1):
		r["acc"] = flt(r.ok) / r.n * 100 if r.n else 0
		r["risk"] = "High - penalties / gate-pass risk" if r.rej or r.late > 1 else "Medium" if r.late else "Low"
		rows.append(r)
	rows.sort(key=lambda r: -(flt(r["rej"]) + flt(r["late"])))
	chart = {"data": {"labels": ["Accepted", "Pending", "Rejected", "Overdue"], "datasets": [{"name": "Items", "values": [sum(flt(r["ok"]) for r in rows), sum(flt(r["pend"]) for r in rows), sum(flt(r["rej"]) for r in rows), sum(flt(r["late"]) for r in rows)]}]}, "type": "donut", "colors": ["#27ae60", "#f7931e", "#c73a28", "#1f2328"], "height": 280}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
