import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Shed", "name", "Link", "Shed", 110], ["Tag", "shed_name", "Data", "", 190], ["Client", "customer", "Link", "Customer", 160], ["Status", "status", "Data"], ["Revenue", "revenue", "Currency"], ["Cost (GL)", "cost", "Currency"], ["Margin", "margin", "Currency"], ["Margin %", "mpct", "Percent"], ["Budget", "budget", "Currency"], ["Budget Used %", "used", "Percent"], ["Overrun", "overrun", "Data"], ["Effort (man-days)", "effort", "Float"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	from shivji_valji.finance import shed_cost_summary
	for s in frappe.get_all("Shed", fields=["name", "shed_name", "customer", "status", "effort_days"]):
		c = shed_cost_summary(s.name)
		rows.append({**s, "revenue": c["revenue"], "cost": c["cost"], "margin": c["revenue"] - c["cost"], "mpct": (c["revenue"] - c["cost"]) / c["revenue"] * 100 if c["revenue"] else 0, "budget": c["budget"],
			"used": c["cost"] / c["budget"] * 100 if c["budget"] else 0, "overrun": "OVERRUN" if c["budget"] and c["cost"] > c["budget"] else "", "effort": s.effort_days})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
