import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Shed", "shed", "Link", "Shed", 110], ["Client", "customer", "Link", "Customer", 170], ["Budget", "budget", "Currency"], ["Actual Cost", "actual", "Currency"], ["Variance", "var", "Currency"], ["Utilised %", "pct", "Percent"], ["Status", "status", "Data", "", 140]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	from shivji_valji.finance import shed_cost_summary
	for s in frappe.get_all("Shed", fields=["name", "customer"]):
		c = shed_cost_summary(s.name)
		if not c["budget"] and not c["cost"]:
			continue
		pct = c["cost"] / c["budget"] * 100 if c["budget"] else 0
		rows.append({"shed": s.name, "customer": s.customer, "budget": c["budget"], "actual": c["cost"], "var": c["budget"] - c["cost"], "pct": pct, "status": "Over budget" if pct > 100 else "Watch (>85%)" if pct > 85 else "Within budget"})
	rows.sort(key=lambda r: -r["pct"])
	chart = {"data": {"labels": [r["shed"] for r in rows[:12]], "datasets": [{"name": "Budget", "values": [r["budget"] for r in rows[:12]]}, {"name": "Actual", "values": [r["actual"] for r in rows[:12]]}]}, "type": "bar", "colors": ["#1f2328", "#f7931e"], "height": 300}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
