import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Item", "name", "Link", "Compliance Calendar Item", 130], ["Client", "customer", "Link", "Customer", 170], ["Requirement", "req", "Data", "", 160], ["Period", "period", "Data"], ["Rejected On", "rdate", "Date"], ["Reason", "reason", "Data", "", 260], ["Action", "action", "Data", "", 200]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.db.sql("select c.name, c.customer, q.document_type req, c.period, j.rejected_on rdate, j.reason, j.action_taken action from `tabCompliance Rejection` j join `tabCompliance Calendar Item` c on c.name=j.parent join `tabClient Compliance Requirement` q on q.name=c.requirement order by j.rejected_on desc", as_dict=1):
		rows.append(r)
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
