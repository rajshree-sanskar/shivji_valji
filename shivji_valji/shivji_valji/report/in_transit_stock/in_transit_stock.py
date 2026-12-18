import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Stock Entry", "se", "Link", "Stock Entry", 130], ["Date", "date", "Date"], ["Shed", "shed", "Link", "Shed", 110], ["Item", "item", "Link", "Item", 140], ["Qty", "qty", "Float"], ["Vehicle", "veh", "Data"], ["LR", "lr", "Data"], ["ETA", "eta", "Datetime"], ["Value", "value", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for r in frappe.db.sql("select b.item_code item, b.actual_qty qty, b.stock_value value from tabBin b where b.warehouse like 'Goods In Transit%%' and b.actual_qty>0", as_dict=1):
		se = frappe.db.sql("select s.name, s.posting_date, s.custom_shed, s.custom_vehicle_no, s.custom_lr_no, s.custom_eta from `tabStock Entry` s join `tabStock Entry Detail` d on d.parent=s.name where s.docstatus=1 and d.item_code=%s and d.t_warehouse like 'Goods In Transit%%' order by s.posting_date desc limit 1", r.item, as_dict=1)
		s = se[0] if se else {}
		rows.append({"se": s.get("name"), "date": s.get("posting_date"), "shed": s.get("custom_shed"), "item": r.item, "qty": r.qty, "veh": s.get("custom_vehicle_no"), "lr": s.get("custom_lr_no"), "eta": s.get("custom_eta"), "value": r.value})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
