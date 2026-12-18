import frappe
from frappe.model.document import Document
from frappe.utils import add_months, flt, getdate


class ShedExtension(Document):
	def validate(self):
		sh = frappe.get_doc("Shed", self.shed)
		self.customer, self.plant, self.current_end_date, self.current_rate = sh.customer, sh.plant, sh.end_date, sh.monthly_rate_psf
		hist = frappe.get_all("Shed", filters={"plant": sh.plant, "product": sh.product}, fields=["monthly_rate_psf"], order_by="end_date desc", limit=3)
		base = max([flt(h.monthly_rate_psf) for h in hist] or [flt(sh.monthly_rate_psf)])
		esc = flt(frappe.db.get_single_value("Shivji Valji Settings", "extension_escalation_pct"))
		self.suggested_rate = round(base * (1 + esc / 100), 2)
		if self.decision != "Dismantle" and not self.new_end_date:
			frappe.throw("New End Date is required for extension / rollover")
		if not self.amendment_draft and self.decision != "Dismantle":
			self.amendment_draft = (f"<p>Dear Sir/Madam,</p><p>Please issue a PO amendment for shed {sh.shed_name} ({sh.plant}) extending the contract from "
				f"{sh.end_date} to {self.new_end_date} at Rs {self.agreed_rate or self.suggested_rate} per sq ft per month.</p>")

	def on_submit(self):
		sh = frappe.get_doc("Shed", self.shed)
		sh.decision = "Extend" if self.decision == "Extend" else self.decision.split(" ")[0]
		if self.decision == "Extend":
			sh.end_date, sh.status, sh.extensions = self.new_end_date, "Extension", (sh.extensions or 0) + 1
			if self.agreed_rate: sh.monthly_rate_psf = self.agreed_rate
			sh.save(ignore_permissions=True)
		elif self.decision.startswith("Rollover"):
			new = frappe.copy_doc(sh)
			new.original_shed = sh.original_shed or sh.name
			new.start_date, new.end_date, new.status, new.extensions = sh.end_date, self.new_end_date, "Live", 0
			new.sales_order = self.amendment_sales_order or sh.sales_order
			if self.agreed_rate: new.monthly_rate_psf = self.agreed_rate
			new.insert(ignore_permissions=True)
			self.db_set("new_shed", new.name)
			sh.status = "Closed" if sh.material_reconciled else sh.status
			sh.save(ignore_permissions=True)
		else:
			sh.status = "Dismantling"
			sh.save(ignore_permissions=True)
			frappe.get_doc({"doctype": "Dismantling Plan", "shed": sh.name}).insert(ignore_permissions=True)
