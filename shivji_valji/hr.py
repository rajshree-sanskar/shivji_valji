"""Workforce: worker file completeness, attendance lock/sync, daily labour costing (R089-R094)."""
import frappe
from shivji_valji.common import default_company
from frappe.utils import add_days, flt, getdate, nowdate


def file_gaps(employee):
	e = frappe.db.get_value("Employee", employee, ["image", "bank_name", "bank_ac_no", "custom_id_number", "custom_uan", "custom_esic_no",
		"custom_medical_expiry", "custom_insurance_expiry", "custom_training_expiry"], as_dict=1)
	if not e:
		return ["Employee not found"]
	today = getdate(nowdate())
	gaps = []
	if not e.custom_id_number: gaps.append("ID")
	if not (e.bank_name and e.bank_ac_no): gaps.append("Bank details")
	if not e.custom_uan: gaps.append("PF (UAN)")
	if not e.custom_esic_no: gaps.append("ESIC")
	if not e.image: gaps.append("Photo")
	for fld, lbl in (("custom_medical_expiry", "Medical"), ("custom_insurance_expiry", "Insurance"), ("custom_training_expiry", "Training")):
		v = e.get(fld)
		if not v: gaps.append(lbl)
		elif getdate(v) < today: gaps.append(f"{lbl} expired")
	return gaps


def check_deployable(employee):
	gaps = file_gaps(employee)
	if gaps:
		frappe.throw(f"Cannot deploy {employee}: incomplete worker file - {', '.join(gaps)}")


def employee_validate(doc, method=None):
	today = getdate(nowdate())
	gaps = []
	for ok, lbl in ((doc.get("custom_id_number"), "ID"), (doc.get("bank_name") and doc.get("bank_ac_no"), "Bank details"), (doc.get("custom_uan"), "PF (UAN)"),
			(doc.get("custom_esic_no"), "ESIC"), (doc.get("image"), "Photo")):
		if not ok:
			gaps.append(lbl)
	for fld, lbl in (("custom_medical_expiry", "Medical"), ("custom_insurance_expiry", "Insurance"), ("custom_training_expiry", "Training")):
		v = doc.get(fld)
		if not v:
			gaps.append(lbl)
		elif getdate(v) < today:
			gaps.append(f"{lbl} expired")
	doc.custom_file_complete = 0 if gaps else 1
	doc.custom_file_gaps = ", ".join(gaps)


def expiry_alerts():
	"""Daily: worker documents expiring in the next 30 days."""
	horizon = add_days(nowdate(), 30)
	for fld, lbl in (("custom_medical_expiry", "Medical fitness"), ("custom_insurance_expiry", "Insurance"), ("custom_training_expiry", "Safety training")):
		for e in frappe.get_all("Employee", filters={"status": "Active", fld: ["between", [nowdate(), horizon]]}, fields=["name", "employee_name", fld]):
			desc = f"{lbl} of {e.employee_name} ({e.name}) expires on {e.get(fld)}"
			if not frappe.db.exists("ToDo", {"description": desc, "status": "Open"}):
				frappe.get_doc({"doctype": "ToDo", "allocated_to": "Administrator", "description": desc, "reference_type": "Employee", "reference_name": e.name, "date": e.get(fld)}).insert(ignore_permissions=True)


# ---------- attendance ----------
@frappe.whitelist()
def attendance_app_punch(employee, timestamp, log_type="IN", device_id="E-fusion"):
	"""Endpoint for the existing attendance app (E-fusion): pushes a punch into HRMS Employee Checkin (R089)."""
	frappe.only_for(["HR User", "HR Manager", "System Manager"])
	if frappe.db.exists("Employee Checkin", {"employee": employee, "time": timestamp}):
		return "duplicate"
	d = frappe.get_doc({"doctype": "Employee Checkin", "employee": employee, "time": timestamp, "log_type": log_type, "device_id": device_id})
	d.insert(ignore_permissions=True)
	return d.name


def attendance_lock_check(doc, method=None):
	"""Block creating/changing attendance inside a locked period (R089)."""
	if frappe.flags.in_patch or frappe.flags.in_install:
		return
	d = doc.attendance_date
	lock = frappe.db.sql("select name from `tabAttendance Lock` where %s between from_date and to_date limit 1", (d,))
	if lock:
		frappe.throw(f"Attendance for {d} is locked ({lock[0][0]}) before payroll. Unlock the period to change it.")


def payroll_lock_check(doc, method=None):
	"""Payroll can only be processed for a period whose attendance is locked."""
	if not frappe.db.sql("select name from `tabAttendance Lock` where from_date<=%s and to_date>=%s limit 1", (doc.start_date, doc.end_date)):
		frappe.throw("Lock the attendance period (Attendance Lock) before processing payroll")


@frappe.whitelist()
def lock_attendance(from_date, to_date):
	frappe.only_for(["HR Manager", "System Manager"])
	d = frappe.get_doc({"doctype": "Attendance Lock", "from_date": from_date, "to_date": to_date, "locked_by": frappe.session.user})
	d.insert()
	return d.name


# ---------- R091 labour cost to shed daily ----------
def post_daily_labour(report):
	co = default_company()
	abbr = frappe.db.get_value("Company", co, "abbr")
	dr, cr = f"Site Labour Cost - {abbr}", f"Labour Cost Absorbed - {abbr}"
	if not (frappe.db.exists("Account", dr) and frappe.db.exists("Account", cr)):
		return
	by_shed = {}
	for c in report.crew:
		if not c.present:
			continue
		rate = flt(frappe.db.get_value("Employee", c.employee, "custom_daily_rate"))
		by_shed[c.shed or report.shed] = by_shed.get(c.shed or report.shed, 0) + rate
	by_shed = {k: v for k, v in by_shed.items() if v}
	if not by_shed:
		return
	accs = []
	for shed, amt in by_shed.items():
		cc = frappe.db.get_value("Shed", shed, "cost_center")
		accs.append({"account": dr, "debit_in_account_currency": amt, "cost_center": cc, "user_remark": f"Labour {report.report_date} {shed}"})
	accs.append({"account": cr, "credit_in_account_currency": sum(by_shed.values()), "cost_center": f"Main - {abbr}"})
	je = frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": co, "posting_date": report.report_date, "accounts": accs,
		"user_remark": f"Daily labour cost posted from Site Daily Report {report.name} (attendance x daily rate)", "custom_shed": report.shed})
	je.insert(ignore_permissions=True)
	je.submit()
	report.db_set("labour_posted", 1)
	frappe.db.set_value("Shed", report.shed, "effort_days", flt(frappe.db.get_value("Shed", report.shed, "effort_days")) + sum(1 for c in report.crew if c.present))
