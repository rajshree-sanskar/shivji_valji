"""Ready-to-send message drafts (collection reminders, PO amendment requests, enquiry replies) built from the record's own data."""
import frappe
from frappe.utils import nowdate


def build_context(draft_type, ref_doctype, ref_name):
	if ref_doctype == "Sales Invoice":
		si = frappe.get_doc("Sales Invoice", ref_name)
		return {"customer": si.customer, "invoice": si.name, "amount": si.outstanding_amount, "due": str(si.due_date), "days_overdue": (frappe.utils.getdate(nowdate()) - frappe.utils.getdate(si.due_date)).days}
	if ref_doctype == "Sales Order":
		so = frappe.get_doc("Sales Order", ref_name)
		return {"customer": so.customer, "so": so.name, "plant": so.get("custom_plant"), "end": str(so.get("custom_contract_end")), "consumed_pct": round(__import__("shivji_valji.sales", fromlist=["x"]).po_consumed_pct(so.name)), "items": [f"{i.item_name} {i.qty} @ {i.rate}" for i in so.items]}
	if ref_doctype == "Lead":
		l = frappe.get_doc("Lead", ref_name)
		return {"lead": l.name, "company": l.company_name, "product": l.custom_product, "area": l.custom_area_sqft, "wording": l.custom_wording, "language": l.custom_language}
	return {"ref": ref_name}


TEMPLATES = {
	"Collection Reminder": "<p>Dear {customer},</p><p>Our invoice {invoice} for {amount} was due on {due} and is {days_overdue} days overdue. Please share the payment date or any document needed to release it.</p><p>Regards,<br>Accounts - Shivji Valji Sheds</p>",
	"PO Amendment Request": "<p>Dear {customer},</p><p>PO {so} for {plant} is {consumed_pct}% consumed and valid until {end}. Please issue an amendment extending quantity/validity for: {items}.</p>",
	"Reply to Enquiry": "<p>Dear {company},</p><p>Thank you for your enquiry for {product} (~{area} sq ft). We will visit the site and share a quotation within 48 hours.</p>",
	"Handover Summary": "<p>Handover summary for {so} - {customer}, plant {plant}, ending {end}: {items}.</p>",
	"Month-end Commentary": "<p>Month-end commentary: {ref}</p>",
}


def make_draft(draft_type, ref_doctype, ref_name):
	"""Create a to-do for the record owner containing a ready-to-send message to review and send."""
	ctx = build_context(draft_type, ref_doctype, ref_name)

	class D(dict):
		def __missing__(self, k):
			return ""

	text = TEMPLATES[draft_type].format_map(D(ctx))
	owner = frappe.db.get_value(ref_doctype, ref_name, "owner")
	owner = owner if owner not in (None, "Guest") else "Administrator"
	d = frappe.get_doc({"doctype": "ToDo", "allocated_to": owner, "description": f"<b>{draft_type}</b> - review and send<br>{text}", "reference_type": ref_doctype, "reference_name": ref_name})
	d.insert(ignore_permissions=True)
	return d.name
