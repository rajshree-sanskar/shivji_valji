import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Month", "month", "Data"], ["Expected Billing", "expected", "Currency"], ["Billed", "billed", "Currency"], ["Variance", "var", "Currency"], ["Credit Notes", "cn", "Currency"], ["Top Credit-note Reason", "reason", "Data", "", 200]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for m in range(5, -1, -1):
		d = getdate(add_months(nowdate(), -m))
		from frappe.utils import get_first_day, get_last_day
		ps, pe = get_first_day(d), get_last_day(d)
		exp = 0; nsh = 0
		for s in frappe.get_all("Shed", filters={"start_date": ["<=", pe], "end_date": [">=", ps], "status": ["!=", "Planned"]}, fields=["monthly_revenue", "start_date", "end_date"]):
			days = (min(getdate(s.end_date), pe) - max(getdate(s.start_date), ps)).days + 1
			exp += flt(s.monthly_revenue) * days / 30.0; nsh += 1
		billed = flt(frappe.db.sql("select sum(base_net_total) from `tabSales Invoice` where docstatus=1 and is_return=0 and posting_date between %s and %s", (ps, pe))[0][0])
		cn = flt(frappe.db.sql("select sum(base_net_total) from `tabSales Invoice` where docstatus=1 and is_return=1 and posting_date between %s and %s", (ps, pe))[0][0])
		rs = frappe.db.sql("select custom_credit_reason, count(*) c from `tabSales Invoice` where docstatus=1 and is_return=1 and posting_date between %s and %s group by 1 order by c desc limit 1", (ps, pe))
		rows.append({"month": d.strftime("%Y-%m"), "expected": exp, "billed": billed, "var": billed - exp, "cn": cn, "reason": rs[0][0] if rs else "", "n_sheds": nsh, "reason_count": rs[0][1] if rs else 0})
	chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [{"name": "Expected", "values": [r["expected"] for r in rows]}, {"name": "Billed", "values": [r["billed"] for r in rows]}]}, "type": "bar"}
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
