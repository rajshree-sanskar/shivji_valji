import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Client", "customer", "Link", "Customer", 170], ["Plant", "plant", "Link", "Client Plant", 100], ["Product", "product", "Link", "Item", 140], ["Year", "yr", "Data"], ["Avg Rate / sq ft / mo", "rate", "Currency"], ["Avg Margin %", "m", "Percent"], ["Avg Cost / sq ft / mo (closed sheds)", "cost", "Currency"], ["YoY Rate Change %", "yoy", "Percent"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	agg = {}
	for s in frappe.get_all("Shed", fields=["customer", "plant", "product", "start_date", "monthly_rate_psf", "margin_pct"]):
		agg.setdefault((s.customer, s.plant, s.product, str(s.start_date.year)), []).append(s)
	keys = sorted(agg)
	prev = {}
	for k in keys:
		v = agg[k]; rate = sum(flt(x.monthly_rate_psf) for x in v) / len(v)
		bm = frappe.db.sql("select avg(actual_cost_psf_pm) from `tabCosting Benchmark` where plant=%s and product=%s", (k[1], k[2]))[0][0]
		pk = (k[0], k[1], k[2])
		rows.append({"customer": k[0], "plant": k[1], "product": k[2], "yr": k[3], "rate": rate, "m": sum(flt(x.margin_pct) for x in v) / len(v), "cost": flt(bm), "yoy": ((rate - prev[pk]) / prev[pk] * 100) if prev.get(pk) else 0, "sheds": len(v), "prev_rate": prev.get(pk)})
		prev[pk] = rate
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
