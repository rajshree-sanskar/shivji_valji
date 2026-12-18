import frappe

ROLES = ["Operations Manager", "Site Supervisor", "Billing Executive", "Collections Executive", "Stores Manager",
	"Compliance Officer", "Director", "Finance Controller", "Billing Checker", "Internal Auditor"]


def run():
	for r in ROLES:
		if not frappe.db.exists("Role", r):
			frappe.get_doc({"doctype": "Role", "role_name": r, "desk_access": 1}).insert(ignore_permissions=True)
	frappe.db.commit()
	print("roles ok")
