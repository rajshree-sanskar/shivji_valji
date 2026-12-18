import frappe
from frappe.model.document import Document
from frappe.utils import flt


class SiteDailyReport(Document):
	def validate(self):
		sh = frappe.db.get_value("Shed", self.shed, ["area_sqft"], as_dict=1)
		if sh and sh.area_sqft:
			self.percent_complete = min(100, flt(self.cumulative_area) / flt(sh.area_sqft) * 100)
		present = [c for c in self.crew if c.present]
		self.headcount = len(present) if present else self.headcount
		sys_present = 0
		for c in self.crew:
			st = frappe.db.get_value("Attendance", {"employee": c.employee, "attendance_date": self.report_date, "docstatus": 1}, "status")
			c.system_attendance = st or "No record"
			if st == "Present":
				sys_present += 1
		self.system_headcount = sys_present
		self.headcount_variance = len(present) - sys_present
		if self.extra_work and not self.extra_work_note:
			frappe.throw("Describe the extra work done")
		from shivji_valji.hr import check_deployable
		for c in present:
			check_deployable(c.employee)

	def on_submit(self):
		if self.extra_work:
			so = frappe.db.get_value("Shed", self.shed, "sales_order")
			frappe.get_doc({"doctype": "Billing Flag", "shed": self.shed, "sales_order": so, "flag_type": "Extra Work", "description": self.extra_work_note,
				"source_doctype": "Site Daily Report", "source_name": self.name}).insert(ignore_permissions=True)
		from shivji_valji.hr import post_daily_labour
		post_daily_labour(self)
