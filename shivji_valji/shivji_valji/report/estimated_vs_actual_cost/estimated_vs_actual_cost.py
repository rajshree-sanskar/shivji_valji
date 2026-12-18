import frappe
from frappe.utils import flt

from shivji_valji.report_utils import beautify, cols

SPEC = [["Project", "project", "Link", "Project", 140], ["Shed", "shed", "Link", "Shed", 100], ["Cost Head", "head", "Data", "", 120], ["Unit", "uom", "Data", "", 90],
	["Est. Qty", "est_qty", "Float"], ["Est. Rate", "est_rate", "Currency"], ["Est. Amount", "est_amount", "Currency"], ["Progress %", "progress", "Percent"],
	["Budget Qty to Date", "bqty", "Float"], ["Actual Qty", "actual_qty", "Float"], ["Consumption %", "cons", "Percent"], ["Budget to Date", "budget", "Currency"], ["Actual Rate", "actual_rate", "Currency"],
	["Actual Amount", "actual", "Currency"], ["Variance", "variance", "Currency"], ["Variance %", "vpct", "Percent"], ["Forecast at Completion", "forecast", "Currency"], ["Status", "status", "Data", "", 120]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	pf = {"custom_shed": ["is", "set"]}
	if filters.project:
		pf["name"] = filters.project
	rows = []
	for p in frappe.get_all("Project", filters=pf, fields=["name", "custom_shed", "custom_progress_pct"], order_by="name"):
		for l in frappe.get_all("Project Cost Line", filters={"parent": p.name, "parenttype": "Project"}, fields=["*"], order_by="idx"):
			st = "Over budget" if flt(l.variance_pct) > 10 else "Watch" if flt(l.variance_pct) > 0 else "Within budget"
			rows.append({"project": p.name, "shed": p.custom_shed, "head": l.cost_head, "uom": l.uom, "est_qty": l.est_qty, "est_rate": l.est_rate, "est_amount": l.est_amount,
				"progress": p.custom_progress_pct, "bqty": l.budget_qty_to_date, "actual_qty": l.actual_qty, "cons": flt(l.actual_qty) / flt(l.est_qty) * 100 if flt(l.est_qty) else 0, "budget": l.budget_to_date, "actual_rate": l.actual_rate,
				"actual": l.actual_amount, "variance": l.variance, "vpct": l.variance_pct, "forecast": l.forecast, "status": st, "source": l.source})
	heads = {}
	for r in rows:
		h = heads.setdefault(r["head"], [0, 0]); h[0] += flt(r["budget"]); h[1] += flt(r["actual"])
	chart = {"data": {"labels": list(heads), "datasets": [{"name": "Budget to date", "values": [round(v[0]) for v in heads.values()]}, {"name": "Actual", "values": [round(v[1]) for v in heads.values()]}]},
		"type": "bar", "colors": ["#8a8f98", "#f7931e"], "height": 280}
	est = sum(flt(r["est_amount"]) for r in rows); bud = sum(flt(r["budget"]) for r in rows); act = sum(flt(r["actual"]) for r in rows)
	summary = [{"label": "Estimated cost", "value": est, "datatype": "Currency"}, {"label": "Budget to date", "value": bud, "datatype": "Currency"},
		{"label": "Actual to date", "value": act, "datatype": "Currency"}, {"label": "Variance", "value": act - bud, "datatype": "Currency", "indicator": "red" if act > bud else "gray"}]
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
