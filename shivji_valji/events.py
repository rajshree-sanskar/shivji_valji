"""Event-driven hand-offs (R113): PO email -> review -> SO -> proforma -> advance -> dispatch -> client notified."""
import frappe
from frappe.utils import flt, nowdate


def so_on_submit(doc, method=None):
	"""SO submitted: milestone-driven proforma for the advance is raised straight away if due, and the owner is tasked."""
	from shivji_valji.billing import generate_due_invoices

	generate_due_invoices(so_name=doc.name)
	frappe.get_doc({"doctype": "ToDo", "allocated_to": doc.get("custom_owner_user") or doc.owner, "description": f"Sales Order {doc.name} created: prepare Handover Pack for operations.", "reference_type": "Sales Order", "reference_name": doc.name}).insert(ignore_permissions=True)


def after_advance_received(so, payment_entry):
	owner = frappe.db.get_value("Sales Order", so, "custom_owner_user") or "Administrator"
	frappe.get_doc({"doctype": "ToDo", "allocated_to": owner, "description": f"Advance received ({payment_entry}) against {so}: raise dispatch / mobilisation indent.", "reference_type": "Sales Order", "reference_name": so}).insert(ignore_permissions=True)


def notify_client_dispatch(se):
	shed = se.get("custom_shed")
	if not shed:
		return
	cust, plant = frappe.db.get_value("Shed", shed, ["customer", "plant"])
	email = frappe.db.sql("select e.email_id from `tabContact Email` e join `tabDynamic Link` l on l.parent=e.parent and l.parenttype='Contact' where l.link_doctype='Customer' and l.link_name=%s and e.is_primary=1 limit 1", cust)
	if not email:
		return
	from shivji_valji.common import safe_sendmail

	safe_sendmail(recipients=[email[0][0]], subject=f"Material dispatched to {plant} - {se.name}", reference_doctype="Stock Entry", reference_name=se.name,
		message=f"<p>Material for your site {plant} has been dispatched.</p><p>Vehicle: {se.get('custom_vehicle_no')}<br>LR: {se.get('custom_lr_no')}<br>ETA: {se.get('custom_eta')}</p>", delayed=True)
