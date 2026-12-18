import csv
import io

import frappe
from frappe.model.document import Document
from frappe.utils import flt


class PaymentRun(Document):
	def validate(self):
		self.total = sum(flt(l.amount) for l in self.lines)
		for l in self.lines:
			if not l.amount:
				l.amount = frappe.db.get_value("Purchase Invoice", l.purchase_invoice, "outstanding_amount")
			if l.mode == "UPI" and not l.upi_id:
				frappe.throw(f"UPI id required on row {l.idx}")

	def on_submit(self):
		buf = io.StringIO()
		w = csv.writer(buf)
		w.writerow(["Beneficiary", "Account/UPI", "IFSC", "Mode", "Amount", "Narration"])
		for l in self.lines:
			ba = frappe.db.get_value("Bank Account", {"party_type": "Supplier", "party": l.supplier, "is_default": 1}, ["bank_account_no", "branch_code"], as_dict=1) or {}
			w.writerow([l.supplier, l.upi_id or ba.get("bank_account_no", ""), ba.get("branch_code", ""), l.mode, l.amount, l.purchase_invoice])
		f = frappe.get_doc({"doctype": "File", "file_name": f"{self.name}-bank-payout.csv", "attached_to_doctype": self.doctype, "attached_to_name": self.name,
			"content": buf.getvalue(), "is_private": 1}).insert(ignore_permissions=True)
		self.db_set({"bank_file": f.file_url, "status": "File Generated"})
