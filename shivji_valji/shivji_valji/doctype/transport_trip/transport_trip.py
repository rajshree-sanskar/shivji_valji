import frappe
from frappe.model.document import Document


class TransportTrip(Document):
	def validate(self):
		sel = [q for q in self.quotes if q.selected]
		if len(sel) > 1:
			frappe.throw("Select only one transporter")
		if self.quotes and len(self.quotes) < 2:
			frappe.msgprint("Get at least two quotes per trip", alert=True)
		if sel:
			self.selected_transporter, self.selected_rate = sel[0].transporter, sel[0].rate
		elif self.quotes:
			low = min(self.quotes, key=lambda q: q.rate)
			frappe.msgprint(f"Lowest quote: {low.transporter} at {low.rate}", alert=True)
