import frappe
from frappe.model.document import Document
from frappe.utils import flt


class MaterialReconciliation(Document):
	def before_validate(self):
		# a brand-new record created without lines (API / quick entry) is filled from the stock movements
		if self.is_new() and self.shed and not self.get("lines"):
			from shivji_valji.matrecon import apply_fetch
			apply_fetch(self)

	def validate(self):
		tot = 0
		for l in self.lines:
			# Balance at site = Issued - Returned - Consumed - Damaged - Lost; the variance is the same quantity
			l.balance_qty = flt(l.issued_qty) - flt(l.returned_qty) - flt(l.consumed_qty) - flt(l.damaged_qty) - flt(l.lost_qty)
			l.variance_qty = l.balance_qty
			l.variance_value = l.variance_qty * flt(l.rate)
			tot += l.variance_value
		self.total_variance_value = tot

	def before_submit(self):
		if flt(self.total_variance_value) and not self.variance_signoff_note:
			frappe.throw("Variance sign-off note is mandatory when issued ≠ returned + consumed + damaged + lost")
		self.signed_off_by = frappe.session.user

	def on_submit(self):
		frappe.db.set_value("Shed", self.shed, "material_reconciled", 1)
		plan = frappe.db.get_value("Dismantling Plan", {"shed": self.shed}, "name")
		if plan:
			frappe.db.set_value("Dismantling Plan", plan, {"reconciliation": self.name, "status": "Reconciled"})
