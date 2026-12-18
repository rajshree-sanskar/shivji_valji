import frappe

DEFAULT_COMPANY = "Shivji Valji Sheds Pvt. Ltd."


def default_company():
	return frappe.defaults.get_global_default("company") if frappe.db.exists("Company", frappe.defaults.get_global_default("company") or "") else DEFAULT_COMPANY


def safe_sendmail(**kw):
	"""Queue an email; if no outgoing Email Account is configured yet, skip quietly."""
	try:
		frappe.sendmail(**kw)
		return True
	except Exception:
		return False
