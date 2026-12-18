import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Month", "month", "Data", "", 100], ["Rent", "rent", "Currency"], ["Mobilisation / Demob", "mob", "Currency"], ["Transport", "trn", "Currency"], ["Repairs & Extras", "oth", "Currency"], ["Total", "tot", "Currency"], ["Value-added Share %", "vas", "Percent"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for k in range(9):
		ms = get_first_day(add_months(nowdate(), -8 + k)); me = get_last_day(ms)
		def g(types):
			return flt(frappe.db.sql("select sum(base_net_total) from `tabSales Invoice` where docstatus=1 and is_return=0 and posting_date between %s and %s and ifnull(custom_charge_type,'') in %s", (ms, me, tuple(types)))[0][0])
		rent = g(["Rent", ""]); mob = g(["Mob/Demob", "Advance"]); trn = g(["Transport"]); oth = g(["Repair", "One-time Charge"])
		tot = rent + mob + trn + oth
		rows.append({"month": ms.strftime("%b %Y"), "rent": rent, "mob": mob, "trn": trn, "oth": oth, "tot": tot, "vas": (tot - rent) / tot * 100 if tot else 0})
	chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [{"name": "Rent", "values": [r["rent"] for r in rows]}, {"name": "Mob/Demob", "values": [r["mob"] for r in rows]}, {"name": "Transport", "values": [r["trn"] for r in rows]}, {"name": "Repairs & Extras", "values": [r["oth"] for r in rows]}]}, "type": "bar", "colors": ["#f7931e", "#c73a28", "#1f2328", "#2f80ed"], "height": 320, "barOptions": {"stacked": 1}}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
