import frappe
from frappe.model.document import Document
from frappe.utils import nowdate


class ComplianceCalendarItem(Document):
	def validate(self):
		prev = self.get_doc_before_save()
		if self.status == "Checked":
			if self.owner_user and frappe.session.user == self.owner_user and "System Manager" not in frappe.get_roles() and frappe.session.user != "Administrator":
				frappe.throw("The checker must be a different person from the preparer")
			self.checker_user = frappe.session.user
		if self.status == "Submitted":
			if not prev or prev.status != "Checked" and self.get("_skip_check") is None and (prev.status not in ("Checked", "Rejected")):
				frappe.throw("A second-person check is required before submission")
			self.submitted_on = nowdate()
