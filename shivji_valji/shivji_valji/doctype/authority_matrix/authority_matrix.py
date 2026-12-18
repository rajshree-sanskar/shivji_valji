import frappe
from frappe.model.document import Document


class AuthorityMatrix(Document):
	def validate(self):
		if self.max_amount and self.max_amount < self.min_amount:
			frappe.throw("Max amount is below min amount")
