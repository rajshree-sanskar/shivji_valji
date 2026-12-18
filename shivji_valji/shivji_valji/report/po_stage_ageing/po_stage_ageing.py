import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Sales Order", "name", "Link", "Sales Order", 130], ["Client", "customer", "Link", "Customer", 170], ["Plant", "plant", "Link", "Client Plant", 100], ["PO Stage", "stage", "Data", "", 150], ["Version", "ver", "Int"], ["Pending With", "pend", "Data", "", 140], ["In Stage Since", "since", "Date"], ["Days in Stage", "age", "Int"], ["Total PO Age (days)", "total_age", "Int"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for so in frappe.get_all("Sales Order", filters={"docstatus": ["<", 2]}, fields=["name", "customer", "custom_plant", "custom_po_stage", "custom_po_version", "custom_pending_with", "custom_stage_since", "po_date", "transaction_date"]):
		since = so.custom_stage_since or so.transaction_date
		rows.append({"name": so.name, "customer": so.customer, "plant": so.custom_plant, "stage": so.custom_po_stage, "ver": so.custom_po_version, "pend": so.custom_pending_with, "since": since,
			"age": date_diff(nowdate(), since), "total_age": date_diff(nowdate(), so.po_date or so.transaction_date), "po_from": so.po_date or so.transaction_date})
	rows.sort(key=lambda r: -(r["age"] or 0))
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
