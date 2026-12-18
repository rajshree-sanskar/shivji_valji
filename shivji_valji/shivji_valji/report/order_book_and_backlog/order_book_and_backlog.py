import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Month", "month", "Data", "", 100], ["Sheds Running", "n", "Int"], ["Area Under Rent (sq ft)", "area", "Float"], ["Contracted Rent", "rent", "Currency"], ["Contracts Ending", "ending", "Int"], ["Rent at Risk (ending)", "risk", "Currency"], ["Cumulative Backlog", "cum", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	cum = 0
	sheds = frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["start_date", "end_date", "area_sqft", "monthly_rate_psf"])
	for k in range(12):
		ms = get_first_day(add_months(nowdate(), k)); me = get_last_day(ms)
		run = [s for s in sheds if getdate(s.start_date) <= me and getdate(s.end_date) >= ms]
		end = [s for s in sheds if ms <= getdate(s.end_date) <= me]
		rent = sum(flt(s.area_sqft) * flt(s.monthly_rate_psf) for s in run); cum += rent
		rows.append({"month": ms.strftime("%b %Y"), "n": len(run), "area": sum(flt(s.area_sqft) for s in run), "rent": rent, "ending": len(end), "risk": sum(flt(s.area_sqft) * flt(s.monthly_rate_psf) for s in end), "cum": cum})
	chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [{"name": "Contracted rent", "values": [r["rent"] for r in rows]}, {"name": "At risk", "values": [r["risk"] for r in rows]}]}, "type": "line", "colors": ["#f7931e", "#c73a28"], "height": 300, "lineOptions": {"regionFill": 1}}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
