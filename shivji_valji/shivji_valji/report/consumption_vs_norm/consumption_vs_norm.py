import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Shed", "shed", "Link", "Shed", 110], ["Item", "item", "Link", "Item", 150], ["Norm / 1000 sq ft", "norm", "Float"], ["Allowed Qty", "allowed", "Float"], ["Issued Qty", "issued", "Float"], ["Variance", "var", "Float"], ["Flag", "flag", "Data"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for s in frappe.get_all("Shed", fields=["name", "area_sqft", "warehouse"]):
		for i in frappe.get_all("Item", filters={"custom_consumption_norm": [">", 0]}, fields=["name", "custom_consumption_norm"]):
			issued = flt(frappe.db.sql("select sum(d.qty) from `tabStock Entry Detail` d join `tabStock Entry` e on e.name=d.parent where e.docstatus=1 and e.custom_shed=%s and d.item_code=%s", (s.name, i.name))[0][0])
			allowed = flt(s.area_sqft) / 1000 * flt(i.custom_consumption_norm)
			rows.append({"shed": s.name, "item": i.name, "norm": i.custom_consumption_norm, "allowed": allowed, "issued": issued, "var": issued - allowed, "flag": "Over norm" if issued > allowed * 1.05 else "", "area": flt(s.area_sqft)})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
