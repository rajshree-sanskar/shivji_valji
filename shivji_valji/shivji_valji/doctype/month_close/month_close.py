import frappe
from frappe.model.document import Document
from frappe.utils import nowdate


class MonthClose(Document):
	def validate(self):
		done = sum(1 for t in self.tasks if t.status == "Done")
		self.percent_done = done / len(self.tasks) * 100 if self.tasks else 0
		for t in self.tasks:
			if t.status == "Done" and not t.done_on:
				t.done_on = nowdate()
		if self.status == "Closed" and done < len(self.tasks):
			frappe.throw("Complete all month-close tasks before closing")
