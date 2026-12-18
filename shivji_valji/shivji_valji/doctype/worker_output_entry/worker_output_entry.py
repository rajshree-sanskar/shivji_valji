import frappe
from frappe.model.document import Document
from frappe.utils import flt


class WorkerOutputEntry(Document):
	def validate(self):
		self.amount = flt(self.output_qty) * flt(self.rate_per_unit)

	def on_submit(self):
		if "Output Pay" not in [c.name for c in frappe.get_all("Salary Component", pluck="name")]:
			return
		a = frappe.get_doc({"doctype": "Additional Salary", "employee": self.employee, "salary_component": "Output Pay", "amount": self.amount, "payroll_date": self.work_date,
			"company": frappe.db.get_value("Employee", self.employee, "company"), "ref_doctype": self.doctype, "ref_docname": self.name, "overwrite_salary_structure_amount": 0})
		a.insert(ignore_permissions=True)
		a.submit()
		self.db_set("additional_salary", a.name)
