import frappe
from frappe.model.document import Document
from frappe.utils import nowdate


class PreventiveMaintenanceTask(Document):
	def validate(self):
		if self.status == "Completed":
			if not self.photo_evidence:
				frappe.throw("Photo evidence is required to complete a PM task")
			if any(not c.done for c in self.checklist):
				frappe.throw("Complete every checklist item first")
			self.completed_on = self.completed_on or nowdate()
