import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Date", "date", "Date"], ["Shed", "shed", "Link", "Shed", 110], ["Report", "name", "Link", "Site Daily Report", 130], ["Supervisor Headcount", "sup", "Int"], ["Attendance-app Headcount", "sysc", "Int"], ["Variance", "var", "Int"], ["Locked for Payroll", "locked", "Check"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.get_all("Site Daily Report", filters={"docstatus": 1}, fields=["name", "report_date", "shed", "headcount", "system_headcount", "headcount_variance"], order_by="report_date desc"):
		lk = frappe.db.sql("select 1 from `tabAttendance Lock` where %s between from_date and to_date limit 1", r.report_date)
		rows.append({"date": r.report_date, "shed": r.shed, "name": r.name, "sup": r.headcount, "sysc": r.system_headcount, "var": r.headcount_variance, "locked": 1 if lk else 0})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
