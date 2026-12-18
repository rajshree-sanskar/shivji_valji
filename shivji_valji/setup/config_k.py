"""Meeting follow-ups (16 Dec): estimated vs actual cost on projects, contract billing schedule from payment terms."""
import random

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.utils import add_days, add_months, date_diff, flt, getdate, nowdate

from shivji_valji.setup.seed_common import CO

R = random.Random(1612)
TODAY = getdate(nowdate())


def fields():
	create_custom_fields({
		"Project": [dict(fieldname="custom_shed", label="Shed", fieldtype="Link", options="Shed", insert_after="project_name", in_standard_filter=1)],
		"Payment Terms Template Detail": [
			dict(fieldname="custom_milestone", label="Billing Milestone", fieldtype="Select", options="\nAdvance\nOn Material Receipt\nOn Handover\nMonthly Instalment\nMob/Demob\nCompletion", insert_after="invoice_portion", in_list_view=1),
			dict(fieldname="custom_trigger", label="Trigger", fieldtype="Select", options="\nDate\nEvent", insert_after="custom_milestone"),
			dict(fieldname="custom_recurring", label="Bill in Monthly Instalments", fieldtype="Check", insert_after="custom_trigger", in_list_view=1),
			dict(fieldname="custom_recurring_basis", label="Instalment Periods", fieldtype="Select", options="Calendar month\nContract month", default="Calendar month", insert_after="custom_recurring", depends_on="custom_recurring"),
		],
	}, update=True)
	from shivji_valji.setup.config_l import layout
	layout()  # cost lines sit in the Project's Costing tab
	frappe.db.commit()


def terms_template():
	name = "Rental 15-15-70 Monthly"
	if frappe.db.exists("Payment Terms Template", name):
		return name
	for t, pct, days in (("Advance on PO", 15, 0), ("On Material Receipt", 15, 15), ("Monthly Instalments", 70, 30)):
		if not frappe.db.exists("Payment Term", t):
			frappe.get_doc({"doctype": "Payment Term", "payment_term_name": t, "invoice_portion": pct, "due_date_based_on": "Day(s) after invoice date", "credit_days": days}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "Payment Terms Template", "template_name": name, "allocate_payment_based_on_payment_terms": 0, "terms": [
		{"payment_term": "Advance on PO", "description": "Advance on PO", "invoice_portion": 15, "due_date_based_on": "Day(s) after invoice date", "credit_days": 0, "custom_milestone": "Advance", "custom_trigger": "Date"},
		{"payment_term": "On Material Receipt", "description": "On receipt of material at client site", "invoice_portion": 15, "due_date_based_on": "Day(s) after invoice date", "credit_days": 15, "custom_milestone": "On Material Receipt", "custom_trigger": "Event"},
		{"payment_term": "Monthly Instalments", "description": "Balance in equal monthly instalments over the contract", "invoice_portion": 70, "due_date_based_on": "Day(s) after invoice date", "credit_days": 30, "custom_milestone": "Monthly Instalment", "custom_trigger": "Date", "custom_recurring": 1, "custom_recurring_basis": "Calendar month"},
	]}).insert(ignore_permissions=True)
	frappe.db.commit()
	return name


def demo_order(tpl):
	"""Use case: new order from Aarav Metro, contract starting mid-month, schedule generated from the terms."""
	if frappe.db.exists("Sales Order", {"po_no": "4500011950"}):
		return frappe.db.get_value("Sales Order", {"po_no": "4500011950"})
	start, end = getdate("2027-01-16"), getdate("2027-06-30")
	months = round(date_diff(end, start) / 30.0, 2)
	area = 10000
	so = frappe.get_doc({"doctype": "Sales Order", "company": CO, "customer": "Aarav Metro Constructions Ltd", "custom_plant": "PLT-00026", "transaction_date": TODAY,
		"delivery_date": end, "po_no": "4500011950", "po_date": TODAY, "custom_po_stage": "Final PO", "custom_contract_start": start, "custom_contract_end": end,
		"payment_terms_template": tpl, "order_type": "Sales",
		"items": [{"item_code": "SHD-PRM-002", "qty": round(area * months), "uom": frappe.db.get_value("Item", "SHD-PRM-002", "stock_uom"), "rate": 14, "delivery_date": end}]})
	so.flags.ignore_mandatory = True
	so.insert(ignore_permissions=True)
	frappe.db.commit()
	return so.name


def projects():
	"""A project per live shed with an estimate by head; actuals then fill in from the logs."""
	made = []
	sheds = frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["name", "shed_name", "customer", "sales_order", "start_date", "end_date", "area_sqft", "cost_center"], order_by="name")
	from shivji_valji.projects import actuals
	for s in sheds:
		if frappe.db.exists("Project", {"custom_shed": s.name}):
			continue
		sdr_start = frappe.db.sql("select min(report_date) from `tabSite Daily Report` where shed=%s", s.name)[0][0]
		if not sdr_start:
			continue
		ps = getdate(sdr_start); pe = getdate(s.end_date)
		prog = max(0.05, min(1.0, date_diff(TODAY, ps) / max(date_diff(pe, ps), 1)))
		lines = []
		for head, rate_default in (("Labour", 650), ("Transport", 9000), ("Material", 180), ("Equipment Hire", 12000), ("Site Expenses", 1500)):
			q, a, _ = actuals(s.name, head)
			drift = R.uniform(0.8, 1.25)  # estimates were made before the job; the job then runs over or under
			est_qty = round(q / prog / drift) if q else round(R.uniform(2, 6))
			est_rate = round((a / q if q and a else rate_default) * R.uniform(0.85, 1.1), -1) or rate_default
			lines.append({"cost_head": head, "est_qty": max(est_qty, 1), "est_rate": est_rate})
		p = frappe.get_doc({"doctype": "Project", "project_name": f"{s.name} {s.shed_name or ''}".strip()[:120], "company": CO, "customer": s.customer, "sales_order": s.sales_order,
			"custom_shed": s.name, "cost_center": s.cost_center, "expected_start_date": ps, "expected_end_date": pe, "status": "Open", "project_type": "External",
			"custom_cost_lines": lines})
		p.flags.ignore_mandatory = True
		p.insert(ignore_permissions=True)
		made.append(p.name)
		frappe.db.commit()
	return made


def run():
	fields()
	tpl = terms_template()
	so = demo_order(tpl)
	pr = projects()
	frappe.clear_cache()
	print("TEMPLATE", tpl, "ORDER", so, "PROJECTS", len(pr))
