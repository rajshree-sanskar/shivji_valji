import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Item", "item", "Link", "Item", 150], ["Type", "typ", "Data", "", 120], ["Cycles", "cycles", "Int"], ["Total Cost", "cost", "Currency"], ["Cost per Cycle", "per", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.db.sql("select item, upkeep_type typ, count(distinct coalesce(shed,'')) + 0 cycles, sum(cost) cost from `tabMaterial Upkeep Entry` group by item, upkeep_type order by item", as_dict=1):
		rows.append({**r, "per": flt(r.cost) / (r.cycles or 1)})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
