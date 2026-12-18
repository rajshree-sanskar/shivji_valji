import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Shed", "shed", "Link", "Shed", 110], ["Client", "customer", "Link", "Customer", 170], ["Reports", "n", "Int"], ["Man-days", "md", "Int"], ["Area Done (sq ft)", "area", "Float"], ["Sq ft per Man-day", "prod", "Float"], ["Labour Cost", "cost", "Currency"], ["Cost per sq ft", "cpsf", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.db.sql("""select d.shed, d.customer, count(distinct d.name) n, sum(c.present) md, sum(distinct d.area_done_today) area from `tabSite Daily Report` d left join `tabSite Crew Row` c on c.parent=d.name where d.docstatus=1 group by d.shed, d.customer""", as_dict=1):
		area = flt(frappe.db.sql("select sum(area_done_today) from `tabSite Daily Report` where shed=%s and docstatus=1", r.shed)[0][0])
		cost = flt(frappe.db.sql("select sum(debit) from `tabJournal Entry Account` a join `tabJournal Entry` j on j.name=a.parent where j.custom_shed=%s and j.docstatus=1 and a.account like 'Site Labour Cost%%'", r.shed)[0][0])
		r["area"] = area; r["md"] = int(r.md or 0); r["prod"] = round(area / r.md, 1) if r.md else 0; r["cost"] = cost; r["cpsf"] = cost / area if area else 0
		rows.append(r)
	rows.sort(key=lambda r: -r["prod"])
	chart = {"data": {"labels": [r["shed"] for r in rows[:12]], "datasets": [{"name": "Sq ft per man-day", "values": [r["prod"] for r in rows[:12]]}]}, "type": "bar", "colors": ["#27ae60"], "height": 280}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
