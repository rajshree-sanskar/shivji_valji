import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Challan (Stock Entry)", "name", "Link", "Stock Entry", 140], ["Job Worker", "jw", "Data", "", 200], ["Item", "item_code", "Link", "Item", 140], ["Qty", "qty", "Float"], ["Sent On", "posting_date", "Date"], ["Age (days)", "age_days", "Int"], ["Return Due (1 yr)", "due_date", "Date"], ["Days Left", "days_left", "Int"], ["Value", "value", "Currency"], ["Carrying Cost / month", "carry", "Currency"], ["Status", "status", "Data"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	from shivji_valji.ops import job_work_challan_rows
	rate = flt(frappe.db.get_single_value("Shivji Valji Settings", "cost_of_money_pct")) / 100
	for r in job_work_challan_rows():
		r["jw"] = r.t_warehouse
		r["carry"] = flt(r.value) * rate / 12
		r["status"] = "OVERDUE - ITC reversal risk" if r["days_left"] < 0 else "Return due soon" if r["days_left"] < 60 else "Within limit"
		r["rate_pct"] = rate * 100
		rows.append(r)
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
