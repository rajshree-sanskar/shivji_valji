import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Client", "customer", "Link", "Customer", 190], ["Billed (12m)", "billed", "Currency"], ["Collected", "paid", "Currency"], ["Outstanding", "out", "Currency"], ["Collection %", "eff", "Percent"], ["DSO (days)", "dso", "Int"], ["Oldest Due (days)", "oldest", "Int"], ["Rating", "rating", "Data", "", 140]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	since = add_days(nowdate(), -365)
	for r in frappe.db.sql("""select customer, sum(base_net_total) billed, sum(base_net_total - outstanding_amount*base_net_total/nullif(grand_total,0)) paid, sum(outstanding_amount) outst,
		max(case when outstanding_amount>0 then datediff(curdate(), due_date) else 0 end) oldest from `tabSales Invoice` where docstatus=1 and is_return=0 and posting_date>=%s group by customer""", since, as_dict=1):
		r["out"] = flt(r.outst)
		r["eff"] = flt(r.paid) / flt(r.billed) * 100 if r.billed else 0
		r["dso"] = int(flt(r.out) / flt(r.billed) * 365) if r.billed else 0
		r["oldest"] = max(int(r.oldest or 0), 0)
		r["rating"] = "Prompt payer" if r["dso"] <= 30 else "Average" if r["dso"] <= 60 else "Slow - escalate"
		rows.append(r)
	rows.sort(key=lambda r: -flt(r["out"]))
	chart = {"data": {"labels": [r["customer"][:20] for r in rows[:10]], "datasets": [{"name": "DSO", "values": [r["dso"] for r in rows[:10]]}]}, "type": "bar", "colors": ["#c73a28"], "height": 280}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
