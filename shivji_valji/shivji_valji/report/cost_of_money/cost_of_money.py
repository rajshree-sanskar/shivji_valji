import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Bucket", "bucket", "Data", "", 240], ["Value Tied Up", "value", "Currency"], ["Annual Cost", "annual_cost", "Currency"], ["Monthly Cost", "monthly_cost", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	from shivji_valji.finance import cost_of_money_rows
	rows = cost_of_money_rows()
	for r in rows:
		r["rate_pct"] = flt(frappe.db.get_single_value("Shivji Valji Settings", "cost_of_money_pct"))
	rows.append({"bucket": "TOTAL", "value": sum(r["value"] for r in rows), "annual_cost": sum(r["annual_cost"] for r in rows), "monthly_cost": sum(r["monthly_cost"] for r in rows)})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
