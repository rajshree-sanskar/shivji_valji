import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Employee", "name", "Link", "Employee", 120], ["Name", "en", "Data", "", 170], ["Type", "wt", "Data"], ["Skill", "sk", "Data"], ["File Complete", "ok", "Check"], ["Gaps", "gaps", "Data", "", 360], ["Deployable", "dep", "Data"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for e in frappe.get_all("Employee", filters={"status": "Active"}, fields=["name", "employee_name", "custom_worker_type", "custom_skill_level", "custom_file_complete", "custom_file_gaps"]):
		rows.append({"name": e.name, "en": e.employee_name, "wt": e.custom_worker_type, "sk": e.custom_skill_level, "ok": e.custom_file_complete, "gaps": e.custom_file_gaps, "dep": "Yes" if e.custom_file_complete else "BLOCKED"})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
