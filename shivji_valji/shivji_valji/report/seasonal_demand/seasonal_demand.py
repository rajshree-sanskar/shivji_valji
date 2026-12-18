import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Month", "month", "Data", "", 100], ["Season", "season", "Data", "", 160], ["Enquiries", "leads", "Int"], ["Quotes", "quotes", "Int"], ["Orders (sq ft)", "area", "Float"], ["Orders (value)", "val", "Currency"], ["Index vs Avg", "idx", "Float"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	mon = {}
	for k in range(12):
		ms = get_first_day(add_months(nowdate(), -11 + k)); me = get_last_day(ms)
		l = frappe.db.count("Lead", {"creation": ["between", [ms, add_days(me, 1)]]})
		q = frappe.db.count("Quotation", {"transaction_date": ["between", [ms, me]], "docstatus": 1})
		o = frappe.db.sql("select coalesce(sum(i.qty / greatest(coalesce(nullif(s.custom_months,0),1),1)),0), coalesce(sum(s.base_grand_total),0) from `tabSales Order` s join `tabSales Order Item` i on i.parent=s.name where s.docstatus=1 and s.transaction_date between %s and %s", (ms, me)) if frappe.get_meta("Sales Order").has_field("custom_months") else frappe.db.sql("select coalesce(sum(i.qty),0), coalesce(sum(s.base_grand_total),0) from `tabSales Order` s join `tabSales Order Item` i on i.parent=s.name where s.docstatus=1 and s.transaction_date between %s and %s", (ms, me))
		season = {6: "Monsoon prep", 7: "Monsoon", 8: "Monsoon", 9: "Monsoon", 10: "Festive / events", 11: "Festive / events", 12: "Winter works", 1: "Winter works", 2: "Pre-summer", 3: "Year-end capex", 4: "Summer works", 5: "Summer works"}[ms.month]
		rows.append({"month": ms.strftime("%b %Y"), "season": season, "leads": l, "quotes": q, "area": flt(o[0][0]), "val": flt(o[0][1])})
	avg = (sum(r["leads"] for r in rows) / 12) or 1
	for r in rows: r["idx"] = round(r["leads"] / avg, 2); r["avg"] = avg
	chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [{"name": "Enquiries", "values": [r["leads"] for r in rows]}, {"name": "Quotes", "values": [r["quotes"] for r in rows]}]}, "type": "line", "colors": ["#f7931e", "#1f2328"], "height": 300, "lineOptions": {"regionFill": 1}}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
