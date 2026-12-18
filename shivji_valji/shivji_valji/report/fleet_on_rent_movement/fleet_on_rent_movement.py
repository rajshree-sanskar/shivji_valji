import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Month", "month", "Data", "", 100], ["Opening Sheds", "open", "Int"], ["New Starts", "new", "Int"], ["Ended", "end", "Int"], ["Closing Sheds", "close", "Int"], ["Net Adds", "net", "Int"], ["Area on Rent (sq ft)", "area", "Float"], ["Avg Rate psf/mo", "rate", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	sheds = frappe.get_all("Shed", fields=["start_date", "end_date", "area_sqft", "monthly_rate_psf", "status"])
	for k in range(10):
		ms = get_first_day(add_months(nowdate(), -7 + k)); me = get_last_day(ms)
		on = lambda d: [s for s in sheds if s.start_date and getdate(s.start_date) <= d and (not s.end_date or getdate(s.end_date) >= d)]
		opn = len(on(add_days(ms, -1))); cl = on(me)
		new = sum(1 for s in sheds if s.start_date and ms <= getdate(s.start_date) <= me); end = sum(1 for s in sheds if s.end_date and ms <= getdate(s.end_date) <= me)
		ar = sum(flt(s.area_sqft) for s in cl)
		rows.append({"month": ms.strftime("%b %Y"), "open": opn, "new": new, "end": end, "close": len(cl), "net": new - end, "area": ar, "rate": sum(flt(s.area_sqft) * flt(s.monthly_rate_psf) for s in cl) / ar if ar else 0})
	chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [{"name": "Sheds on rent", "values": [r["close"] for r in rows]}, {"name": "New starts", "values": [r["new"] for r in rows]}, {"name": "Ended", "values": [r["end"] for r in rows]}]}, "type": "line", "colors": ["#f7931e", "#27ae60", "#c73a28"], "height": 320, "lineOptions": {"regionFill": 1}}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
