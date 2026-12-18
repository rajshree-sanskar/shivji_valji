import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Client Group", "grp", "Data", "", 170], ["Client", "customer", "Link", "Customer", 170], ["Plant", "plant", "Link", "Client Plant", 100], ["Invoice", "name", "Link", "Sales Invoice", 130], ["Contract (SO)", "so", "Link", "Sales Order", 120], ["Owner", "owner_user", "Link", "User", 130], ["Outstanding", "out", "Currency"], ["Days Overdue", "days", "Int"], ["Bucket", "bucket", "Data"], ["Stuck Reason", "reason", "Data", "", 150], ["Interest Accrued", "interest", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	st = frappe.get_cached_doc("Shivji Valji Settings")
	for si in frappe.get_all("Sales Invoice", filters={"docstatus": 1, "outstanding_amount": [">", 0]}, fields=["name", "customer", "custom_plant", "outstanding_amount", "due_date", "custom_stuck_reason", "custom_owner_user"]):
		days = date_diff(nowdate(), si.due_date)
		c = frappe.db.get_value("Customer", si.customer, ["custom_group_client", "custom_interest_rate", "custom_contract_ref"], as_dict=1)
		rate = flt(c.custom_interest_rate) or (flt(st.late_interest_pct) if c.custom_contract_ref else 0)
		so = frappe.db.get_value("Sales Invoice Item", {"parent": si.name}, "sales_order")
		rows.append({"grp": c.custom_group_client or si.customer, "customer": si.customer, "plant": si.custom_plant, "name": si.name, "so": so, "owner_user": si.custom_owner_user, "out": si.outstanding_amount, "days": max(days, 0),
			"bucket": "Not due" if days <= 0 else "0-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "90+", "reason": si.custom_stuck_reason,
			"interest": round(flt(si.outstanding_amount) * rate / 100 * max(days, 0) / 365, 2), "rate": rate, "due": si.due_date, "raw_days": days})
	if filters.group_by == "Plant": rows.sort(key=lambda r: r["plant"] or "")
	elif filters.group_by == "Owner": rows.sort(key=lambda r: r["owner_user"] or "")
	elif filters.group_by == "Contract": rows.sort(key=lambda r: r["so"] or "")
	else: rows.sort(key=lambda r: r["grp"])
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
