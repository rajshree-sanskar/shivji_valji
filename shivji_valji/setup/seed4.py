import frappe
from shivji_valji.setup.seed_common import *


def run():
	for dt, st in (("Customer", "Approved"), ("Supplier", "Approved")):
		if frappe.get_meta(dt).has_field("workflow_state"):
			frappe.db.sql(f"update `tab{dt}` set workflow_state=%s where ifnull(workflow_state,'')=''", st)
	frappe.db.sql("update `tabQuotation` set workflow_state='Approved' where docstatus=1 and ifnull(workflow_state,'')<>'Approved'")
	frappe.db.sql("update `tabPayment Entry` set workflow_state='Approved' where docstatus=1 and ifnull(workflow_state,'')=''")
	frappe.db.set_single_value("Shivji Valji Settings", "po_required_above", 50000)
	workflows(True)
	frappe.db.commit()
	for dt in ["Customer", "Client Plant", "Contact", "Lead", "Rental Costing", "Quotation", "Sales Order", "Shed", "Sales Invoice", "Payment Entry", "Purchase Invoice", "Journal Entry", "Employee", "Attendance", "Site Daily Report", "Site Visit Log", "Site Diary Entry", "Site Issue",
			"Preventive Maintenance Task", "Transport Trip", "Warehouse Work Log", "Material Upkeep Entry", "Promise to Pay", "Reverse Auction", "Account Plan", "Compliance Calendar Item", "Month Close", "MIS Target", "Billing Flag", "Joint Measurement", "Meeting", "Call Log", "Forecast Scenario"]:
		print(f"{dt:30}{frappe.db.count(dt)}")
	print("SI outstanding", frappe.db.sql("select count(*), sum(outstanding_amount) from `tabSales Invoice` where docstatus=1")[0])
