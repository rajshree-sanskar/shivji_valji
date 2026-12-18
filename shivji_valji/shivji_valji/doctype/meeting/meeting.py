import frappe
from frappe.model.document import Document


class Meeting(Document):
	def on_update(self):
		for a in self.actions:
			if a.owner_user and not a.todo:
				td = frappe.get_doc({"doctype": "ToDo", "allocated_to": a.owner_user, "description": f"[{self.title}] {a.action}", "date": a.due_date, "reference_type": "Meeting", "reference_name": self.name}).insert(ignore_permissions=True)
				frappe.db.set_value("Meeting Action", a.name, "todo", td.name)
