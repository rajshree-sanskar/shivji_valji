import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Sales Order", "so", "Link", "Sales Order", 130], ["Client", "customer", "Link", "Customer", 170], ["Plant", "plant", "Link", "Client Plant", 100], ["Segment", "segment", "Data"], ["Product", "item", "Link", "Item", 130], ["First Quote Rate", "first_rate", "Currency"], ["Final PO Rate", "final_rate", "Currency"], ["Realisation %", "realisation_pct", "Percent"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	from shivji_valji.sales import price_realisation_rows
	rows = price_realisation_rows()
	seg = {}
	for r in rows:
		if r.get("realisation_pct") is not None:
			seg.setdefault(r["segment"] or "-", []).append(r["realisation_pct"])
	chart = {"data": {"labels": list(seg), "datasets": [{"name": "Avg realisation %", "values": [round(sum(v) / len(v), 1) for v in seg.values()]}]}, "type": "bar"}
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
