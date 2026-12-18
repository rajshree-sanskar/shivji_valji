import os

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

LOGO = "/assets/shivji_valji/images/shivji-logo.png"
PO_STAGES = "\nLOI\nDraft PO\nFinal PO\nReturned with Comments\nMutually Approved\nAmended"


def run():
	custom_fields()
	masters()
	branding()
	workspace()
	frappe.db.commit()
	print("customisation done")


def custom_fields():
	cf = {
		"Customer": [
			dict(fieldname="sv_sec", label="Shivji Valji", fieldtype="Section Break", insert_after="image"),
			dict(fieldname="custom_group_client", label="Parent Group", fieldtype="Link", options="Customer", insert_after="sv_sec"),
			dict(fieldname="custom_account_tier", label="Account Tier", fieldtype="Select", options="\nA - Key Account\nB - Growth\nC - Transactional", insert_after="custom_group_client", in_list_view=1),
			dict(fieldname="custom_health", label="Account Health", fieldtype="Select", options="\nGreen\nAmber\nRed", insert_after="custom_account_tier"),
			dict(fieldname="custom_cb", fieldtype="Column Break", insert_after="custom_health"),
			dict(fieldname="custom_last_contact", label="Last Contact Date", fieldtype="Date", insert_after="custom_cb"),
			dict(fieldname="custom_approved_by", label="New Client Approved By", fieldtype="Link", options="User", insert_after="custom_last_contact", read_only=1),
		],
		"Lead": [
			dict(fieldname="sv_sec", label="Enquiry Details", fieldtype="Section Break", insert_after="utm_source"),
			dict(fieldname="custom_product", label="Product Enquired", fieldtype="Link", options="Item", reqd=1, insert_after="sv_sec"),
			dict(fieldname="custom_area_sqft", label="Approx. Area (sq ft)", fieldtype="Float", insert_after="custom_product"),
			dict(fieldname="custom_est_value", label="Estimated Contract Value", fieldtype="Currency", insert_after="custom_area_sqft"),
			dict(fieldname="custom_cb", fieldtype="Column Break", insert_after="custom_est_value"),
			dict(fieldname="custom_language", label="Enquiry Language", fieldtype="Select", options="English\nHindi\nMarathi\nGujarati\nOther", reqd=1, insert_after="custom_cb"),
			dict(fieldname="custom_tier", label="Lead Tier", fieldtype="Select", options="\nTier 1 - Site visit in 2 days\nTier 2 - Site visit in 7 days\nTier 3 - Remote qualification", insert_after="custom_language", in_list_view=1),
			dict(fieldname="custom_wording", label="Enquiry Wording", fieldtype="Small Text", reqd=1, insert_after="custom_tier"),
		],
		"Quotation": [
			dict(fieldname="custom_plant", label="Plant / Site", fieldtype="Link", options="Client Plant", insert_after="party_name"),
			dict(fieldname="custom_rental_costing", label="Rental Costing", fieldtype="Link", options="Rental Costing", insert_after="custom_plant"),
			dict(fieldname="custom_version", label="Quote Version", fieldtype="Int", default="1", insert_after="custom_rental_costing"),
		],
		"Sales Order": [
			dict(fieldname="sv_sec", label="Shed Contract", fieldtype="Section Break", insert_after="po_date"),
			dict(fieldname="custom_plant", label="Plant / Site", fieldtype="Link", options="Client Plant", reqd=1, insert_after="sv_sec", in_standard_filter=1),
			dict(fieldname="custom_po_stage", label="PO Stage", fieldtype="Select", options=PO_STAGES, insert_after="custom_plant", in_standard_filter=1),
			dict(fieldname="custom_pending_with", label="Pending With", fieldtype="Data", insert_after="custom_po_stage"),
			dict(fieldname="custom_cb", fieldtype="Column Break", insert_after="custom_pending_with"),
			dict(fieldname="custom_contract_start", label="Contract Start", fieldtype="Date", insert_after="custom_cb"),
			dict(fieldname="custom_contract_end", label="Contract End", fieldtype="Date", insert_after="custom_contract_start"),
			dict(fieldname="custom_handover_signed", label="Ops Handover Signed Off", fieldtype="Check", insert_after="custom_contract_end"),
			dict(fieldname="custom_billing_sec", label="Billing Schedule", fieldtype="Section Break", insert_after="custom_handover_signed"),
			dict(fieldname="custom_billing_schedule", label="Billing Schedule", fieldtype="Table", options="Billing Milestone", insert_after="custom_billing_sec"),
		],
		"Sales Invoice": [
			dict(fieldname="custom_plant", label="Plant / Site", fieldtype="Link", options="Client Plant", insert_after="customer"),
			dict(fieldname="custom_stuck_reason", label="Why Not Paid", fieldtype="Select", options="\nPortal Upload Pending\nDocuments Missing\nDispute\nPO Pending", insert_after="custom_plant"),
		],
		"Item": [
			dict(fieldname="custom_tracking", label="Tracking Class", fieldtype="Select", options="\nRentable Shed Product\nSerialised Reusable\nBulk Reusable\nConsumable", insert_after="item_group", in_list_view=1, in_standard_filter=1),
			dict(fieldname="custom_spec", label="Specification", fieldtype="Small Text", insert_after="description"),
		],
	}
	create_custom_fields(cf, update=True)
	# R007: source & industry mandatory on a lead
	make_property_setter("Lead", "utm_source", "reqd", 1, "Check")
	make_property_setter("Lead", "industry", "reqd", 1, "Check")


def masters():
	for n in ["Steel", "Sugar", "Cement", "Oil & Gas", "Glass", "Agriculture", "Infrastructure", "Construction", "Manufacturing", "Warehousing & Logistics", "Beverages", "Telecom", "Chemicals", "Ports & Shipping"]:
		if not frappe.db.exists("Industry Type", n):
			frappe.get_doc({"doctype": "Industry Type", "industry": n}).insert()
	for n in ["Website", "Email", "Phone", "WhatsApp", "Referral", "Tender Portal"]:
		if not frappe.db.exists("UTM Source", n):
			frappe.get_doc({"doctype": "UTM Source", "name": n, "slug": n.lower().replace(" ", "-")}).insert()
	for n in ["Square Foot", "Nos", "Kg", "Metre"]:
		if not frappe.db.exists("UOM", n):
			frappe.get_doc({"doctype": "UOM", "uom_name": n}).insert()
	for n in ["Sheds", "Reusable Material", "Consumables"]:
		if not frappe.db.exists("Item Group", n):
			frappe.get_doc({"doctype": "Item Group", "item_group_name": n, "parent_item_group": "All Item Groups", "is_group": 1}).insert()
	for n in ["Temporary Sheds", "Permanent & Industrial Sheds", "Specialty Structures"]:
		if not frappe.db.exists("Item Group", n):
			frappe.get_doc({"doctype": "Item Group", "item_group_name": n, "parent_item_group": "Sheds"}).insert()
	for n in ["Group Client", "Legal Entity"]:
		if not frappe.db.exists("Customer Group", n):
			frappe.get_doc({"doctype": "Customer Group", "customer_group_name": n, "parent_customer_group": "All Customer Groups"}).insert()


def attach(doctype, name, field, path, fname=None):
	"""Attach a local image file to a doc and set the given image field."""
	from frappe.utils.file_manager import save_file

	fname = fname or os.path.basename(path)
	with open(path, "rb") as fh:
		f = save_file(fname, fh.read(), doctype, name, is_private=0)
	frappe.db.set_value(doctype, name, field, f.file_url)
	return f.file_url


def branding():
	logo = frappe.get_app_path("shivji_valji", "public", "images", "shivji-logo.png")
	co = default_company()
	for f in frappe.get_all("File", filters={"attached_to_doctype": "Company", "attached_to_name": co}, pluck="name"):
		frappe.delete_doc("File", f, force=1)
	url = attach("Company", co, "company_logo", logo, "shivji-valji-logo.png")
	frappe.db.set_value("Company", co, {"website": "https://shivjivalji.com", "email": "info@shivjivalji.com", "phone_no": "+91 99309 24189"})
	for dt, fld in (("Website Settings", "app_logo"), ("Navbar Settings", "app_logo")):
		frappe.db.set_single_value(dt, fld, url)
	frappe.db.set_single_value("Website Settings", "app_name", "Shivji Valji Sheds")
	frappe.db.set_single_value("Website Settings", "brand_html", f'<img src="{url}" style="max-height:32px">')
	frappe.db.set_single_value("System Settings", "app_name", "Shivji Valji Sheds")
	frappe.db.set_value("Company", co, "tax_id", "27AAACS0000A1Z5") if False else None


def workspace():
	import json

	name = "Shivji Valji"
	if frappe.db.exists("Workspace", name):
		frappe.delete_doc("Workspace", name, force=1)
	short = [
		("Client Plant", "Client Plant", "DocType"), ("Shed", "Shed", "DocType"), ("Rental Costing", "Rental Costing", "DocType"),
		("Lead", "Lead", "DocType"), ("Quotation", "Quotation", "DocType"), ("Sales Order", "Sales Order", "DocType"),
		("Item", "Item", "DocType"), ("Shed Contract Expiry", "Shed Contract Expiry", "Report"), ("Customer 360", "Customer 360", "Report"),
	]
	content = [{"id": "h1", "type": "header", "data": {"text": '<span class="h4"><b>Shivji Valji Sheds - Operations Cockpit</b></span>', "col": 12}}]
	for i, (lbl, _, _) in enumerate(short):
		content.append({"id": f"s{i}", "type": "shortcut", "data": {"shortcut_name": lbl, "col": 3}})
	ws = frappe.get_doc({
		"doctype": "Workspace", "name": name, "label": name, "title": name, "module": "Shivji Valji", "public": 1,
		"content": json.dumps(content), "icon": "building",
		"shortcuts": [
			{"label": l, "link_to": t, "type": ty, **({"doc_view": "List"} if ty == "DocType" else {})} for l, t, ty in short
		],
	})
	ws.insert(ignore_permissions=True)
