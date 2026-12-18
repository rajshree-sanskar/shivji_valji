import random

import frappe
from frappe.model.document import Document


class InternalAuditSample(Document):
	def before_insert(self):
		self.draw()

	@frappe.whitelist()
	def draw(self):
		self.set("lines", [])
		if self.area == "Billing":
			rows = frappe.get_all("Sales Invoice", filters={"docstatus": 1, "posting_date": ["between", [self.period_from, self.period_to]]}, fields=["name", "customer as party", "grand_total as amount"])
			dt = "Sales Invoice"
		else:
			rows = frappe.get_all("Payment Entry", filters={"docstatus": 1, "payment_type": "Pay", "posting_date": ["between", [self.period_from, self.period_to]]}, fields=["name", "party", "paid_amount as amount"])
			dt = "Payment Entry"
		for r in random.sample(rows, min(len(rows), int(self.sample_size or 10))):
			self.append("lines", {"ref_doctype": dt, "ref_name": r.name, "party": r.party, "amount": r.amount})
