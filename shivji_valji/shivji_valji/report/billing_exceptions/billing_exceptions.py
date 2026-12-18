import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Shed", "name", "Link", "Shed", 110], ["Tag", "shed_name", "Data", "", 200], ["Client", "customer", "Link", "Customer", 170], ["Plant", "plant", "Link", "Client Plant", 100], ["Period Start", "ps", "Date"], ["Period End", "pe", "Date"], ["Expected Billing", "expected", "Currency"], ["Billed", "billed", "Currency"], ["Unbilled", "gap", "Currency"], ["Issue", "issue", "Data", "", 220]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	from frappe.utils import get_first_day, get_last_day
	d = getdate(filters.month + "-01") if filters.month else getdate(add_months(nowdate(), -1))
	ps, pe = get_first_day(d), get_last_day(d)
	for s in frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension", "Closed"]], "start_date": ["<=", pe], "end_date": [">=", ps]}, fields=["name", "shed_name", "customer", "plant", "monthly_revenue", "start_date", "end_date"]):
		days = (min(getdate(s.end_date), pe) - max(getdate(s.start_date), ps)).days + 1
		exp = flt(s.monthly_revenue) * days / 30.0
		billed = flt(frappe.db.sql("select sum(base_net_total) from `tabSales Invoice` where custom_shed=%s and docstatus<2 and is_return=0 and custom_charge_type in ('Rent','') and (custom_bill_from<=%s and custom_bill_to>=%s)", (s.name, pe, ps))[0][0])
		billed_by_period = billed != 0
		if billed == 0:
			billed = flt(frappe.db.sql("select sum(base_net_total) from `tabSales Invoice` where custom_shed=%s and docstatus<2 and is_return=0 and posting_date between %s and %s", (s.name, ps, pe))[0][0])
		issue = "No invoice for the period" if billed == 0 else ("Under-billed" if billed < exp * 0.98 else "")
		if issue:
			rows.append({"name": s.name, "shed_name": s.shed_name, "customer": s.customer, "plant": s.plant, "ps": ps, "pe": pe, "expected": exp, "billed": billed, "gap": exp - billed, "issue": issue, "rev": flt(s.monthly_revenue), "days": days, "basis": "period" if billed_by_period else "posting"})
	summary = [{"label": "Total leakage (unbilled)", "value": sum(r["gap"] for r in rows), "datatype": "Currency", "indicator": "Red"}, {"label": "Sheds with issues", "value": len(rows), "datatype": "Int", "indicator": "Orange"}]
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
