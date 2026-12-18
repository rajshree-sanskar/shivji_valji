import frappe
from frappe.model.document import Document
from frappe.utils import date_diff


class WarehouseWorkLog(Document):
	def validate(self):
		if self.returned_on and self.ready_for_dispatch_on:
			self.turnaround_days = date_diff(self.ready_for_dispatch_on, self.returned_on)
