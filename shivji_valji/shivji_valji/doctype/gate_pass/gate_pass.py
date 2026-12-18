import frappe
from frappe.model.document import Document


class GatePass(Document):
	def validate(self):
		from shivji_valji.hr import file_gaps
		bad = []
		for w in self.workers:
			gaps = file_gaps(w.employee)
			w.file_status = "Complete" if not gaps else "Missing: " + ", ".join(gaps)
			emp = frappe.db.get_value("Employee", w.employee, "custom_id_number")
			w.id_number = emp
			if gaps:
				bad.append(f"{w.employee_name or w.employee}: {', '.join(gaps)}")
		reqs = frappe.get_all("Client Compliance Requirement", filters={"customer": self.customer}, pluck="document_type")
		self.required_docs = ", ".join(reqs)
		if bad and self.status in ("Ready", "Submitted to Client", "Issued"):
			frappe.throw("No deployment without a complete worker file:<br>" + "<br>".join(bad))
