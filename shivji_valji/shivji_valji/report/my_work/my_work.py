import frappe
from frappe.utils import date_diff, getdate, nowdate, strip_html_tags

from shivji_valji.handoff import client_of, task_state
from shivji_valji.report_utils import beautify, cols

SPEC = [["Task", "task", "Data", "", 380], ["Document", "ref_name", "Dynamic Link", "ref_type", 170], ["Type", "ref_type", "Data", "", 110], ["Client", "client", "Data", "", 190],
	["Due Date", "due", "Date", "", 100], ["Days Delayed", "days_delayed", "Int", "", 100], ["Task Age (days)", "task_age", "Int", "", 110], ["Status", "task_status", "Data", "", 130]]


def execute(filters=None):
	today = nowdate()
	rows = []
	for t in frappe.get_all("ToDo", filters={"allocated_to": frappe.session.user, "status": "Open"}, fields=["name", "description", "reference_type", "reference_name", "date", "creation"]):
		late, txt = task_state(t.date, today)
		rows.append({"task": strip_html_tags(t.description or "")[:240], "ref_type": t.reference_type, "ref_name": t.reference_name, "client": client_of(t.reference_type, t.reference_name),
			"due": t.date, "days_delayed": late, "created": str(t.creation)[:10], "task_age": max(date_diff(getdate(today), getdate(t.creation)), 0), "task_status": txt, "_k": (0 if late else 1 if txt == "Due today" else 2, -late, str(t.date or "9999"))})
	rows.sort(key=lambda r: r.pop("_k"))
	n = {k: sum(1 for r in rows if r["task_status"].startswith(k)) for k in ("Delayed", "Due today", "On time")}
	chart = {"data": {"labels": list(n), "datasets": [{"name": "Tasks", "values": list(n.values())}]}, "type": "donut", "colors": ["#2b2f36", "#f7931e", "#c9ccd1"], "height": 260}
	summary = [{"label": "My open tasks", "value": len(rows), "datatype": "Int"}, {"label": "Due today", "value": n["Due today"], "datatype": "Int"},
		{"label": "Delayed", "value": n["Delayed"], "datatype": "Int", "indicator": "red" if n["Delayed"] else "gray"}]
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
