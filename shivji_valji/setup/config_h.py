"""Native desk views for the rental business: Gantt/Calendar, Kanban boards, Map, and curated Dashboards."""
import json

import frappe

from shivji_valji.setup.config_a import RESULTS, step

CAL = [("Preventive Maintenance Task", "title", "due_date", "due_date"), ("Transport Trip", "to_location", "trip_date", "trip_date"),
	("Gate Pass", "customer", "valid_from", "valid_to"), ("Dismantling Plan", "shed", "planned_start", "planned_end"), ("Site Visit Log", "purpose", "check_in", "check_out")]
KAN = [("Shed Lifecycle", "Shed", "status", [("Planned", "Gray"), ("Mobilising", "Blue"), ("Live", "Green"), ("Extension", "Orange"), ("Dismantling", "Red"), ("Closed", "Gray")]),
	("SO Stage Board", "Sales Order", "custom_po_stage", [("LOI", "Gray"), ("Draft PO", "Blue"), ("Returned with Comments", "Red"), ("Final PO", "Orange"), ("Mutually Approved", "Green"), ("Amended", "Purple")]),
	("Site Issue Board", "Site Issue", "status", [("Open", "Red"), ("In Progress", "Orange"), ("Closed", "Green")]),
	("PM Task Board", "Preventive Maintenance Task", "status", [("Open", "Blue"), ("In Progress", "Orange"), ("Overdue", "Red"), ("Completed", "Green")]),
	("Compliance Board", "Compliance Calendar Item", "status", [("Pending", "Gray"), ("Prepared", "Blue"), ("Checked", "Purple"), ("Submitted", "Orange"), ("Accepted", "Green"), ("Rejected", "Red")]),
	("Dismantling Board", "Dismantling Plan", "status", [("Planned", "Gray"), ("In Progress", "Blue"), ("Material Returned", "Orange"), ("Reconciled", "Purple"), ("Closed", "Green")])]
DASH = {
	"Rental Business": (["Live Sheds", "Area Under Contract (sq ft)", "Billed This Month (Net)", "Receivables Outstanding", "Contracts Ending in 30 Days", "Open Pipeline Value"],
		["Monthly Rent Billing", "Monthly Collections", "Sheds by Product", "Sheds by Status", "Sheds by Condition", "Customers by Industry"]),
	"Collections and Cash": (["Collections This Month", "Receivables Outstanding", "Overdue Invoices", "Broken Payment Promises"], ["Monthly Collections", "Invoices by Stuck Reason", "Promises to Pay by Status", "Billing Flags by Status"]),
	"Site Operations and Safety": (["Open Site Issues", "Critical Site Issues Open", "Overdue PM Tasks", "Compliance Items Pending", "Workers with Incomplete File"],
		["Site Issues by Severity", "Site Reports by Stage", "Monthly Site Reports", "PM Tasks by Status", "Transport Trips by Vehicle", "Compliance by Status"]),
	"Sales and Market": (["Open Leads", "Open Quotations", "Quotations Won", "Quotations Lost", "Open Pipeline Value"], ["Monthly New Leads", "Leads by Industry", "Quotations by Status", "Monthly Quotations", "Sales Orders by PO Stage", "Leads by Source"]),
}


@step
def views():
	for dt, subj, sd, ed in CAL:
		if not frappe.db.exists("Calendar View", dt):
			frappe.get_doc({"doctype": "Calendar View", "name": dt, "reference_doctype": dt, "subject_field": subj, "start_date_field": sd, "end_date_field": ed}).insert(ignore_permissions=True)
	for name, dt, fld, cols in KAN:
		if frappe.db.exists("Kanban Board", name):
			continue
		frappe.get_doc({"doctype": "Kanban Board", "name": name, "kanban_board_name": name, "reference_doctype": dt, "field_name": fld, "private": 0, "show_labels": 0,
			"columns": [{"column_name": c, "status": "Active", "indicator": ind} for c, ind in cols]}).insert(ignore_permissions=True)
	# map view needs coordinates on each shed (taken from its client plant)
	frappe.db.sql("update tabShed s join `tabClient Plant` p on p.name=s.plant set s.latitude=p.latitude, s.longitude=p.longitude where ifnull(s.latitude,0)=0 and ifnull(p.latitude,0)!=0")


@step
def dashboards():
	for name, (cards, charts) in DASH.items():
		if frappe.db.exists("Dashboard", name):
			frappe.delete_doc("Dashboard", name, force=1)
		frappe.get_doc({"doctype": "Dashboard", "dashboard_name": name, "module": "Shivji Valji", "is_default": 0, "is_standard": 0,
			"cards": [{"card": c} for c in cards if frappe.db.exists("Number Card", c)],
			"charts": [{"chart": c, "width": "Half"} for c in charts if frappe.db.exists("Dashboard Chart", c)]}).insert(ignore_permissions=True)


def run():
	views(); dashboards()
	print("\n".join(f"{n}: {r}" for n, r in RESULTS))
