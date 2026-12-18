import frappe
from frappe.model.document import Document


class JointMeasurement(Document):
	def validate(self):
		if self.period_to < self.period_from:
			frappe.throw("Period To is before Period From")
		clash = frappe.db.sql("select name from `tabJoint Measurement` where shed=%s and docstatus=1 and name!=%s and period_from<=%s and period_to>=%s",
			(self.shed, self.name, self.period_to, self.period_from))
		if clash:
			frappe.throw(f"Overlaps with signed measurement {clash[0][0]}")

	def before_submit(self):
		if not (self.supervisor_sign and self.client_sign):
			frappe.throw("Both supervisor and client signatures are required to submit a joint measurement")
