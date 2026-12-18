import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Exception", "typ", "Data", "", 220], ["Reference", "ref", "Data", "", 180], ["Party / User", "party", "Data", "", 170], ["Amount", "amt", "Currency"], ["Date", "date", "Date"], ["Detail", "detail", "Data", "", 320]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	from shivji_valji.approvals import bank_detail_changes, split_bill_rows
	for pe in frappe.db.sql("select name, party, paid_amount, posting_date from `tabPayment Entry` pe where docstatus=1 and payment_type='Pay' and party_type='Supplier' and not exists (select 1 from `tabPayment Entry Reference` r where r.parent=pe.name and r.reference_doctype='Purchase Order') and not exists (select 1 from `tabPayment Entry Reference` r where r.parent=pe.name and r.reference_doctype='Purchase Invoice')", as_dict=1):
		rows.append({"typ": "Payment without PO / bill", "ref": pe.name, "party": pe.party, "amt": pe.paid_amount, "date": pe.posting_date, "detail": "Advance/direct payment with no PO or invoice reference"})
	for s in split_bill_rows():
		rows.append({"typ": "Bills split under PO limit", "ref": s["bills"], "party": s["supplier"], "amt": s["total"], "date": None, "detail": f"{s['count']} bills within {s['window_days']} days, each below {s['limit']}"})
	for b in bank_detail_changes():
		rows.append({"typ": "Vendor bank detail changed", "ref": b.bank_account, "party": b.changed_by, "amt": 0, "date": getdate(b.changed_on), "detail": "Bank account number modified"})
	for v in frappe.get_all("Authority Violation", fields=["name", "reference_doctype", "reference_name", "user", "amount", "detected_on", "detail"]):
		rows.append({"typ": "Approval outside matrix", "ref": f"{v.reference_doctype} {v.reference_name}", "party": v.user, "amt": v.amount, "date": getdate(v.detected_on), "detail": v.detail})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
