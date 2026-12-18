import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Worker / Team", "who", "Data", "", 180], ["Activity", "act", "Data"], ["Jobs", "jobs", "Int"], ["Qty Handled", "qty", "Float"], ["Avg Turnaround (days)", "ta", "Float"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.db.sql("select coalesce(worker, team) who, activity act, count(*) jobs, sum(qty) qty, avg(turnaround_days) ta from `tabWarehouse Work Log` group by 1,2 order by qty desc", as_dict=1):
		rows.append(r)
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
