import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Dimension", "dim", "Data", "", 120], ["Value", "val", "Data", "", 200], ["Repairs", "n", "Int"], ["Repair Cost", "cost", "Currency"], ["Billable", "bill", "Int"], ["Repairs per Shed", "per", "Float"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	by = filters.by or "Design (Shed Type)"
	rp = frappe.db.sql("select s.name shed, s.product, s.customer, s.plant, p.state, r.cause, r.labour_cost+r.material_cost cost, r.billable from `tabShed Repair` r join tabShed s on s.name=r.parent left join `tabClient Plant` p on p.name=s.plant", as_dict=1)
	key = {"Design (Shed Type)": "product", "Client": "customer", "Site Condition (State)": "state", "Cause": "cause"}[by]
	agg = {}
	for r in rp:
		a = agg.setdefault(r.get(key) or "-", {"n": 0, "cost": 0, "bill": 0, "sheds": set()})
		a["n"] += 1; a["cost"] += flt(r.cost); a["bill"] += cint(r.billable); a["sheds"].add(r.shed)
	for k, a in sorted(agg.items(), key=lambda x: -x[1]["n"]):
		rows.append({"dim": by, "val": k, "n": a["n"], "cost": a["cost"], "bill": a["bill"], "per": a["n"] / len(a["sheds"]), "sheds": len(a["sheds"])})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
