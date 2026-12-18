import frappe
from frappe.model.document import Document
from frappe.utils import flt


class SiteCostAllocation(Document):
	def validate(self):
		if not self.lines:
			for s in frappe.get_all("Shed", filters={"plant": self.plant, "status": ["in", ["Live", "Extension", "Mobilising"]]}, fields=["name", "area_sqft"]):
				self.append("lines", {"shed": s.name, "area_sqft": s.area_sqft})
		tot = sum(flt(l.area_sqft) for l in self.lines) if self.basis == "Area" else len(self.lines)
		for l in self.lines:
			l.share_pct = (flt(l.area_sqft) if self.basis == "Area" else 1) / tot * 100 if tot else 0
			l.amount = flt(self.amount) * l.share_pct / 100

	def on_submit(self):
		co = frappe.db.get_value("Account", self.expense_account, "company")
		accs = [{"account": self.expense_account, "debit_in_account_currency": l.amount, "cost_center": frappe.db.get_value("Shed", l.shed, "cost_center") or None, "user_remark": f"{self.name} {l.shed}"} for l in self.lines]
		accs.append({"account": self.paid_from, "credit_in_account_currency": self.amount})
		je = frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": co, "posting_date": self.posting_date, "accounts": accs,
			"user_remark": f"Shared site cost split by {self.basis.lower()} across {len(self.lines)} sheds - {self.name}"})
		je.insert(ignore_permissions=True)
		je.submit()
		self.db_set("journal_entry", je.name)
