import frappe
from frappe.utils import get_first_day_of_week, nowdate

from shivji_valji.report_utils import beautify, cols

SPEC = [["Person", "person", "Link", "User", 220], ["Open Tasks", "open", "Int"], ["Due Today", "due_today", "Int"], ["Delayed", "delayed", "Int"], ["Done This Week", "done_week", "Int", "", 120], ["Oldest Delay (days)", "oldest", "Int", "", 130], ["Oldest Task Age (days)", "oldest_age", "Int", "", 150]]


def execute(filters=None):
	today, wk = nowdate(), get_first_day_of_week(nowdate(), as_str=True)
	data = frappe.db.sql("""select allocated_to person,
		sum(status='Open') open_n,
		sum(status='Open' and date=%(t)s) due_today,
		sum(status='Open' and date<%(t)s) delayed_n,
		sum(status='Closed' and date(modified)>=%(w)s) done_week,
		max(case when status='Open' and date<%(t)s then datediff(%(t)s, date) else 0 end) oldest,
		max(case when status='Open' then datediff(%(t)s, date(creation)) else 0 end) oldest_age
		from tabToDo where allocated_to is not null and allocated_to!='' group by allocated_to""", {"t": today, "w": wk}, as_dict=1)
	rows = [{"person": d.person, "open": int(d.open_n or 0), "due_today": int(d.due_today or 0), "delayed": int(d.delayed_n or 0), "done_week": int(d.done_week or 0), "oldest": int(d.oldest or 0), "oldest_age": int(d.oldest_age or 0)} for d in data]
	rows = [r for r in rows if r["open"] or r["done_week"]]
	rows.sort(key=lambda r: (-r["delayed"], -r["open"]))
	chart = {"data": {"labels": [r["person"].split("@")[0] for r in rows], "datasets": [{"name": "On time or due today", "values": [r["open"] - r["delayed"] for r in rows]}, {"name": "Delayed", "values": [r["delayed"] for r in rows]}]},
		"type": "bar", "colors": ["#c9ccd1", "#f7931e"], "height": 280, "barOptions": {"stacked": 1}}
	summary = [{"label": "Open tasks", "value": sum(r["open"] for r in rows), "datatype": "Int"}, {"label": "Due today", "value": sum(r["due_today"] for r in rows), "datatype": "Int"},
		{"label": "Delayed", "value": sum(r["delayed"] for r in rows), "datatype": "Int", "indicator": "red"}, {"label": "Done this week", "value": sum(r["done_week"] for r in rows), "datatype": "Int"}]
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
