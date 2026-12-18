import random

import frappe
from frappe.utils import add_days, add_months, getdate, nowdate

CO = "Shivji Valji Sheds Pvt. Ltd."
AB = "SVS"
TODAY = getdate(nowdate())
R = random.Random(2026)
WF = ["Customer Approval", "Early Start Approval Flow", "Hiring Approval", "Payment Approval", "Purchase Order Approval", "Quotation Pricing Approval", "Salary Change Approval", "Site Advance Approval", "Vendor Onboarding Approval"]


def backdate(doctype, name, when):
	"""Set creation/modified so lists, dashboards and trend charts look organic."""
	frappe.db.sql(f"update `tab{doctype}` set creation=%s, modified=%s where name=%s", (when, when, name))


def safe(label):
	def deco(fn):
		def w(*a, **k):
			try:
				r = fn(*a, **k)
				frappe.db.commit()
				print("OK  ", label, r if r is not None else "")
			except Exception as e:
				frappe.db.rollback()
				import traceback
				print("FAIL", label, traceback.format_exc().splitlines()[-1][:220])
		return w
	return deco


def workflows(active):
	for w in WF:
		frappe.db.set_value("Workflow", w, "is_active", 1 if active else 0)
	frappe.db.commit()
	frappe.clear_cache()
