import frappe
from frappe.model.document import Document


class DismantlingPlan(Document):
	def validate(self):
		if self.status == "Closed":
			if not self.reconciliation or frappe.db.get_value("Material Reconciliation", self.reconciliation, "docstatus") != 1:
				frappe.throw("A shed cannot be closed until its material reconciliation is signed off")
