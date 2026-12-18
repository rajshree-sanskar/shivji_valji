import frappe
from frappe.model.document import Document


class SiteChecklist(Document):
	def validate(self):
		if not self.results:
			for i in frappe.get_doc("Site Checklist Template", self.template).items:
				self.append("results", {"check": i.check, "critical": i.critical})

	def before_submit(self):
		if any(not r.result for r in self.results):
			frappe.throw("Fill the result of every check point")

	def on_submit(self):
		n = 0
		for r in self.results:
			if r.result == "Not OK":
				n += 1
				frappe.get_doc({"doctype": "Site Issue", "shed": self.shed, "checklist": self.name, "title": r.check, "severity": "Critical" if r.critical else "Minor",
					"description": r.remark}).insert(ignore_permissions=True)
		self.db_set("issues_raised", n)
