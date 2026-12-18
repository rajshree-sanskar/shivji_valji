import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Item", "item", "Link", "Item", 150], ["Warehouse", "wh", "Link", "Warehouse", 200], ["Qty", "qty", "Float"], ["Value", "value", "Currency"], ["Last Movement", "last", "Date"], ["Days Idle", "days", "Int"], ["Carrying Cost / month", "carry", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	rate = flt(frappe.db.get_single_value("Shivji Valji Settings", "cost_of_money_pct")) / 100
	for b in frappe.db.sql("select b.item_code, b.warehouse, b.actual_qty qty, b.stock_value v, (select max(posting_date) from `tabStock Ledger Entry` l where l.item_code=b.item_code and l.warehouse=b.warehouse) last from tabBin b where b.actual_qty>0 and (b.warehouse like 'Yard%%' or b.warehouse like 'Stores%%' or b.warehouse like 'Job Work%%')", as_dict=1):
		d = date_diff(nowdate(), b["last"]) if b["last"] else 0
		if d >= flt(filters.min_days or 0):
			rows.append({"item": b.item_code, "wh": b.warehouse, "qty": b.qty, "value": b.v, "last": b["last"], "days": d, "carry": flt(b.v) * rate / 12, "rate_pct": rate * 100})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
