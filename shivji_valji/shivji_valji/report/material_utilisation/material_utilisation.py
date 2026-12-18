import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Material", "item", "Link", "Item", 160], ["Name", "name", "Data", "", 200], ["Total Qty", "total", "Float"], ["At Client Sites", "deployed", "Float"], ["In Yard", "yard", "Float"], ["In Transit / Job Work", "other", "Float"], ["Utilisation %", "util", "Percent"], ["Status", "status", "Data", "", 160]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.db.sql("""select b.item_code item, i.item_name name, sum(b.actual_qty) total,
		sum(case when b.warehouse like 'Site %%' then b.actual_qty else 0 end) deployed,
		sum(case when b.warehouse like 'Yard%%' or b.warehouse like 'Stores%%' then b.actual_qty else 0 end) yard
		from tabBin b join tabItem i on i.name=b.item_code where i.custom_tracking in ('Serialised Reusable','Bulk Reusable') group by b.item_code, i.item_name""", as_dict=1):
		r["other"] = flt(r.total) - flt(r.deployed) - flt(r.yard)
		r["util"] = flt(r.deployed) / flt(r.total) * 100 if r.total else 0
		r["status"] = "On target (65-75%)" if 65 <= r.util <= 75 else "Idle stock - push for rental" if r.util < 60 else "Healthy" if r.util < 65 else "Near stock-out - buy / refurbish"
		rows.append(r)
	chart = {"data": {"labels": [r["item"] for r in rows], "datasets": [{"name": "Utilisation %", "values": [round(r["util"], 1) for r in rows]}]}, "type": "bar", "colors": ["#f7931e"], "height": 280}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
