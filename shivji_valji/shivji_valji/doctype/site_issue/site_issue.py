import frappe
from frappe.model.document import Document
from frappe.utils import add_days, nowdate


class SiteIssue(Document):
	def validate(self):
		if not self.target_date:
			self.target_date = add_days(nowdate(), 2 if self.severity == "Critical" else 7)
		if self.status == "Closed":
			if not self.closure_note:
				frappe.throw("Closure note required")
			self.closed_on = self.closed_on or nowdate()
