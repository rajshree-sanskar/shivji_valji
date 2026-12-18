import frappe
from frappe.utils import flt

from shivji_valji.report_utils import beautify, cols

SPEC = [["Project", "project", "Link", "Project", 130], ["Shed", "shed", "Link", "Shed", 100], ["KPI", "kpi", "Data", "", 140], ["Unit", "uom", "Data", "", 80],
	["Budgeted", "budgeted", "Float", "", 100], ["Actual", "actual", "Float", "", 100], ["Consumption %", "consumption", "Percent", "", 110], ["Progress %", "progress", "Percent", "", 100],
	["Variance", "variance", "Float", "", 100], ["Status", "status", "Data", "", 100]]

# KPI -> (cost head on the Project cost lines, unit label)
KPIS = [("Man-days", "Labour", "Man-days"), ("Vehicle trips", "Transport", "Trips"), ("Material units", "Material", "Nos")]


def _status(variance_pct):
	# same thresholds as Estimated vs Actual Cost: more than 10% over budget-to-date = Over, above budget = Watch
	return "Over" if variance_pct > 10 else "Watch" if variance_pct > 0 else "On track"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	pf = {"custom_shed": ["is", "set"]}
	if filters.project:
		pf["name"] = filters.project
	if filters.shed:
		pf["custom_shed"] = filters.shed
	rows = []
	for p in frappe.get_all("Project", filters=pf, fields=["name", "custom_shed", "custom_progress_pct"], order_by="name"):
		prog = flt(p.custom_progress_pct)
		lines = {l.cost_head: l for l in frappe.get_all("Project Cost Line", filters={"parent": p.name, "parenttype": "Project"},
			fields=["cost_head", "est_qty", "actual_qty", "budget_qty_to_date"])}
		for kpi, head, uom in KPIS:
			l = lines.get(head)
			if not l:
				continue
			bud, act, btd = flt(l.est_qty), flt(l.actual_qty), flt(l.budget_qty_to_date)
			vp = (act - btd) / btd * 100 if btd else 0
			rows.append({"project": p.name, "shed": p.custom_shed, "kpi": kpi, "uom": uom, "budgeted": bud, "actual": act,
				"consumption": act / bud * 100 if bud else 0, "progress": prog, "variance": act - btd, "status": _status(vp), "btd": btd})
		rows.append({"project": p.name, "shed": p.custom_shed, "kpi": "Execution progress", "uom": "%", "budgeted": 100, "actual": prog, "consumption": prog,
			"progress": prog, "variance": 0, "status": "On track", "btd": prog})
	if filters.status:
		rows = [r for r in rows if r["status"] == filters.status]
	qty = [r for r in rows if r["kpi"] != "Execution progress"]
	agg = {}
	for r in qty:
		a = agg.setdefault(r["kpi"], [0, 0]); a[0] += r["budgeted"]; a[1] += r["actual"]
	chart = {"data": {"labels": list(agg), "datasets": [{"name": "Budgeted", "values": [round(v[0], 1) for v in agg.values()]}, {"name": "Actual", "values": [round(v[1], 1) for v in agg.values()]}]},
		"type": "bar", "colors": ["#8a8f98", "#f7931e"], "height": 280} if agg else None
	cnt = lambda s: sum(1 for r in qty if r["status"] == s)
	summary = [{"label": "Projects", "value": len({r["project"] for r in rows}), "datatype": "Int"},
		{"label": "On track", "value": cnt("On track"), "datatype": "Int"}, {"label": "Watch", "value": cnt("Watch"), "datatype": "Int"},
		{"label": "Over", "value": cnt("Over"), "datatype": "Int", "indicator": "red" if cnt("Over") else "gray"}]
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
