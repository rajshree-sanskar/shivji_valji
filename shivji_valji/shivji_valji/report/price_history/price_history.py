import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Date", "date", "Date"], ["Client", "customer", "Link", "Customer", 170], ["Plant", "plant", "Link", "Client Plant", 100], ["Product", "item", "Link", "Item", 140], ["Size (sq ft)", "area", "Float"], ["Duration (months)", "months", "Int"], ["Rate / sq ft / mo", "rate", "Currency"], ["Source", "src", "Data"], ["Doc", "doc", "Dynamic Link", "doc_type", 140], ["Doc Type", "doc_type", "Data", "", 100]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for so in frappe.get_all("Sales Order", filters={"docstatus": 1}, fields=["name", "customer", "custom_plant", "transaction_date", "custom_contract_start", "custom_contract_end"]):
		for i in frappe.get_all("Sales Order Item", filters={"parent": so.name}, fields=["item_code", "rate", "qty"]):
			m = max(1, date_diff(so.custom_contract_end, so.custom_contract_start) // 30) if so.custom_contract_end else 1
			rows.append({"date": so.transaction_date, "customer": so.customer, "plant": so.custom_plant, "item": i.item_code, "area": i.qty / m, "months": m, "qty": i.qty, "c_from": so.custom_contract_start, "c_to": so.custom_contract_end, "rate": i.rate, "src": "Final PO", "doc": so.name, "doc_type": "Sales Order"})
	for q in frappe.get_all("Quotation", filters={"docstatus": ["<", 2], "quotation_to": "Customer"}, fields=["name", "party_name", "custom_plant", "transaction_date"]):
		for i in frappe.get_all("Quotation Item", filters={"parent": q.name}, fields=["item_code", "rate", "qty"]):
			rows.append({"date": q.transaction_date, "customer": q.party_name, "plant": q.custom_plant, "item": i.item_code, "area": 0, "months": 0, "rate": i.rate, "src": "Quote", "doc": q.name, "doc_type": "Quotation"})
	rows = [r for r in rows if (not filters.customer or r["customer"] == filters.customer)]
	rows.sort(key=lambda r: r["date"] or "", reverse=True)
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
