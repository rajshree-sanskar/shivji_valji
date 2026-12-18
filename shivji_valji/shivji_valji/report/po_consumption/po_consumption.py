import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Sales Order", "name", "Link", "Sales Order", 130], ["Client", "customer", "Link", "Customer", 170], ["Item", "item", "Link", "Item", 130], ["PO Qty", "qty", "Float"], ["Billed Qty", "billed", "Float"], ["Balance Qty", "balance", "Float"], ["% Consumed", "pct", "Percent"], ["PO Valid Till", "end", "Date"], ["Days Left", "days", "Int"], ["Alert", "alert", "Data"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	st = frappe.get_cached_doc("Shivji Valji Settings")
	for so in frappe.get_all("Sales Order", filters={"docstatus": 1}, fields=["name", "customer", "custom_contract_end"]):
		for i in frappe.get_all("Sales Order Item", filters={"parent": so.name}, fields=["item_code", "qty", "billed_amt", "rate"]):
			billed = flt(i.billed_amt) / flt(i.rate) if flt(i.rate) else 0
			pct = billed / flt(i.qty) * 100 if i.qty else 0
			days = date_diff(so.custom_contract_end, nowdate()) if so.custom_contract_end else 999
			alert = "Critical" if pct >= flt(st.po_alert_pct_2) else "Warning" if pct >= flt(st.po_alert_pct_1) else "Expiring" if 0 <= days <= 30 else ""
			rows.append({"name": so.name, "customer": so.customer, "item": i.item_code, "qty": i.qty, "billed": billed, "balance": flt(i.qty) - billed, "pct": pct, "end": so.custom_contract_end, "days": days, "alert": alert, "billed_amt": flt(i.billed_amt), "rate": flt(i.rate), "a1": flt(st.po_alert_pct_1), "a2": flt(st.po_alert_pct_2)})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
