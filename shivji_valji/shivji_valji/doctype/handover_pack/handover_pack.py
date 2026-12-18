import frappe
from frappe.model.document import Document
from frappe.utils import flt, nowdate


class HandoverPack(Document):
	def validate(self):
		so = frappe.get_doc("Sales Order", self.sales_order)
		self.customer, self.plant = so.customer, so.get("custom_plant")
		self.start_date, self.end_date = so.get("custom_contract_start"), so.get("custom_contract_end")
		items = [f"{i.item_name}: {i.qty} {i.uom} @ {i.rate}" for i in so.items]
		if not self.scope:
			self.scope = "<br>".join(items)
		self.area_sqft = flt(so.items[0].qty) / max(1, (frappe.utils.date_diff(self.end_date, self.start_date) // 30)) if self.start_date and self.end_date and so.items else 0
		self.payment_milestones = "<br>".join(f"{m.milestone}: {m.percent}% - {frappe.utils.fmt_money(m.amount)} ({m.due_date or 'on event'})" for m in so.get("custom_billing_schedule") or [])
		if not self.contacts:
			self.contacts = "\n".join(f"{c.name}: {frappe.db.get_value('Contact', c.name, 'designation')}" for c in frappe.get_all("Dynamic Link", filters={"link_doctype": "Customer", "link_name": so.customer, "parenttype": "Contact"}, fields=["parent as name"]))
		if self.plant and not self.compliance_needs:
			reqs = frappe.get_all("Client Compliance Requirement", filters={"customer": so.customer}, fields=["document_type", "portal"])
			self.compliance_needs = "; ".join(f"{r.document_type} via {r.portal}" for r in reqs)

	def before_submit(self):
		self.signoff_done, self.ops_signoff_by, self.ops_signoff_on = 1, frappe.session.user, nowdate()
		if "Operations Manager" not in frappe.get_roles() and "System Manager" not in frappe.get_roles():
			frappe.throw("Only Operations can sign off a handover pack")

	def on_submit(self):
		frappe.db.set_value("Sales Order", self.sales_order, "custom_handover_signed", 1)
		mark_milestone_event(self.sales_order, "On Handover", self.name)


def mark_milestone_event(so, milestone, ref):
	from shivji_valji.billing import fire_milestone_event
	fire_milestone_event(so, milestone, "Handover Pack", ref)
