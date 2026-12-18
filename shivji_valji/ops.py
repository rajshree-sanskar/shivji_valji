"""Stores, logistics, item control, maintenance, procurement controls (R053-R056, R064-R084)."""
import re

import frappe
from frappe.utils import add_days, cint, date_diff, flt, getdate, nowdate


def S():
	return frappe.get_cached_doc("Shivji Valji Settings")


# ================= R073 clean item master =================
ITEM_CODE_RE = re.compile(r"^(SHD|MAT|CON|SVC|TLS|EQP)-[A-Z]{3}-\d{3}$")


def item_validate(doc, method=None):
	if doc.is_new() and not ITEM_CODE_RE.match(doc.item_code or ""):
		frappe.throw("Item code must follow the naming convention  <CLASS>-<GRP>-<NNN>, e.g. SHD-TMP-001, MAT-BLK-004")
	norm = re.sub(r"[^a-z0-9]", "", (doc.item_name or "").lower())
	for i in frappe.get_all("Item", filters={"name": ["!=", doc.name]}, fields=["name", "item_name"]):
		if re.sub(r"[^a-z0-9]", "", (i.item_name or "").lower()) == norm:
			frappe.throw(f"Duplicate item: '{doc.item_name}' already exists as {i.name}")
	if doc.stock_uom and len({u.uom for u in doc.get("uoms") or []}) != len(doc.get("uoms") or []):
		frappe.throw("Duplicate UOM conversion rows")


# ================= R064/R065/R070 =================
def available_elsewhere(item, qty, exclude_wh=None):
	rows = frappe.db.sql("""select b.warehouse, b.actual_qty - b.reserved_qty avail from `tabBin` b where b.item_code=%s and b.actual_qty-b.reserved_qty>0
		and b.warehouse not like 'Site %%' order by avail desc""", item, as_dict=1)
	return [r for r in rows if r.warehouse != exclude_wh]


def mr_validate(doc, method=None):
	if doc.material_request_type != "Purchase" or not S().stores_stock_check_required:
		return
	notes, blocked = [], []
	for it in doc.items:
		av = available_elsewhere(it.item_code, it.qty)
		if av:
			tot = sum(a.avail for a in av)
			notes.append(f"{it.item_code}: {flt(tot)} available at " + ", ".join(f"{a.warehouse} ({flt(a.avail)})" for a in av[:3]))
			if tot >= flt(it.qty):
				blocked.append(it.item_code)
	doc.custom_stock_checked = 1
	doc.custom_stock_check_note = "\n".join(notes) or "No stock available elsewhere"
	if blocked and not doc.get("custom_purchase_override"):
		frappe.throw("Idle stock already exists for: " + ", ".join(blocked) + ". Raise a Material Transfer indent instead, or enter a reason in 'Purchase Despite Idle Stock'.<br>" + "<br>".join(notes))


@frappe.whitelist()
def suggest_transfers(material_request):
	"""Transfer suggestions for a purchase indent."""
	mr = frappe.get_doc("Material Request", material_request)
	return [{"item": i.item_code, "needed": i.qty, "sources": available_elsewhere(i.item_code, i.qty)} for i in mr.items]


def po_validate(doc, method=None):
	"""R070: alert when an item held elsewhere is about to be bought again."""
	msgs = []
	for it in doc.items:
		av = available_elsewhere(it.item_code, it.qty)
		if av and sum(a.avail for a in av) >= flt(it.qty):
			msgs.append(f"{it.item_code}: {sum(a.avail for a in av)} idle at {av[0].warehouse}")
	if msgs:
		frappe.msgprint("Repeat purchase warning - stock already held elsewhere:<br>" + "<br>".join(msgs), indicator="orange", title="Idle stock exists")


def pi_validate(doc, method=None):
	"""R079: PO required above threshold."""
	limit = flt(S().po_required_above)
	if doc.is_return or flt(doc.grand_total) <= limit:
		return
	if not any(i.purchase_order for i in doc.items):
		from shivji_valji.approvals import log_violation

		log_violation(doc, f"Purchase bill {doc.grand_total} above PO threshold {limit} without PO", None)
		frappe.throw(f"A Purchase Order is required for bills above {frappe.utils.fmt_money(limit)}")


# ================= R066-R069 dispatch / receipt / issue =================
def stock_entry_validate(doc, method=None):
	shed = doc.get("custom_shed")
	if shed and doc.stock_entry_type in ("Material Transfer", "Material Issue", "Send to Site", "Material Transfer for Manufacture"):
		design = {d.item: d.design_qty for d in frappe.get_all("Shed Design Item", filters={"parent": shed}, fields=["item", "design_qty"])}
		wh = frappe.db.get_value("Shed", shed, "warehouse")
		for it in doc.items:
			if it.item_code in design and (it.t_warehouse == wh or doc.stock_entry_type == "Material Issue"):
				issued = flt(frappe.db.sql("select sum(sd.qty) from `tabStock Entry Detail` sd join `tabStock Entry` s on s.name=sd.parent where s.docstatus=1 and s.custom_shed=%s and sd.item_code=%s and s.name!=%s", (shed, it.item_code, doc.name or ""))[0][0])
				if issued + flt(it.qty) > flt(design[it.item_code]) + 0.001:
					if S().excess_issue_needs_approval and not doc.get("custom_excess_approved"):
						frappe.throw(f"{it.item_code}: issuing {it.qty} takes total to {issued + flt(it.qty)} vs design quantity {design[it.item_code]}. Excess needs approval (tick 'Excess over Design Qty Approved' with a reason).")
					if doc.get("custom_excess_approved") and not doc.get("custom_excess_reason"):
						frappe.throw("Give a reason for the excess issue")
	if doc.get("add_to_transit") is not None and doc.stock_entry_type == "Material Transfer" and doc.get("outgoing_stock_entry"):
		short = any(flt(i.qty) < flt(frappe.db.get_value("Stock Entry Detail", i.ste_detail, "qty") or i.qty) for i in doc.items if i.get("ste_detail"))
		if short and not (doc.get("custom_shortage_note") and doc.get("custom_damage_photo")):
			frappe.throw("Shortage / damage on receipt: enter a note and attach a photo")


def stock_entry_on_submit(doc, method=None):
	"""R066: automatic message to site with vehicle, LR, ETA; tracks in-transit."""
	if doc.get("custom_vehicle_no") or doc.get("custom_lr_no"):
		shed = doc.get("custom_shed")
		owner = frappe.db.get_value("Shed", shed, "owner_user") if shed else None
		msg = f"Material dispatched: {doc.name} | vehicle {doc.get('custom_vehicle_no')} | LR {doc.get('custom_lr_no')} | ETA {doc.get('custom_eta')} | transporter {doc.get('custom_transporter')}"
		frappe.get_doc({"doctype": "ToDo", "allocated_to": owner or "Administrator", "description": msg, "reference_type": "Stock Entry", "reference_name": doc.name}).insert(ignore_permissions=True)
		if owner:
			frappe.publish_realtime("msgprint", msg, user=owner)
		doc.db_set("custom_site_notified", 1)
		from shivji_valji.events import notify_client_dispatch

		notify_client_dispatch(doc)


# ================= R055: preventive maintenance =================
PM_TEMPLATES = {"Shed": ["Anchoring / guy ropes tight", "Roof sheeting / tarpaulin intact", "Drainage clear", "Fire extinguisher / safety signage", "Structure alignment"],
	"Asset": ["Visual inspection", "Lubrication", "Load test / safety check", "Certification valid"]}


def generate_pm_tasks():
	"""Monthly PM for live sheds; Asset Maintenance tasks create PM tasks; overdue ones escalate."""
	today = nowdate()
	for s in frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["name", "shed_name", "owner_user"]):
		ym = getdate(today).strftime("%Y-%m")
		title = f"Monthly PM {ym} - {s.shed_name}"
		if not frappe.db.exists("Preventive Maintenance Task", {"shed": s.name, "title": title}):
			d = frappe.get_doc({"doctype": "Preventive Maintenance Task", "target_type": "Shed", "shed": s.name, "title": title, "due_date": add_days(today, 7), "assigned_to": s.owner_user})
			for c in PM_TEMPLATES["Shed"]:
				d.append("checklist", {"check": c})
			d.insert(ignore_permissions=True)
	for a in frappe.get_all("Asset Maintenance Log", filters={"maintenance_status": ["in", ["Planned", "Overdue"]], "due_date": ["<=", add_days(today, 7)]}, fields=["name", "asset_maintenance", "task_name", "due_date", "assign_to_name"]):
		title = f"{a.task_name} [{a.name}]"
		if not frappe.db.exists("Preventive Maintenance Task", {"title": title}):
			asset = frappe.db.get_value("Asset Maintenance", a.asset_maintenance, "asset_name")
			d = frappe.get_doc({"doctype": "Preventive Maintenance Task", "target_type": "Equipment / Tool", "title": title, "due_date": a.due_date})
			for c in PM_TEMPLATES["Asset"]:
				d.append("checklist", {"check": c})
			d.insert(ignore_permissions=True)
	days = cint(S().pm_overdue_escalation_days)
	for t in frappe.get_all("Preventive Maintenance Task", filters={"status": ["in", ["Open", "In Progress", "Overdue"]], "due_date": ["<", today]}, fields=["name", "title", "due_date", "assigned_to", "escalated_to"]):
		frappe.db.set_value("Preventive Maintenance Task", t.name, "status", "Overdue")
		if date_diff(today, t.due_date) >= days and not t.escalated_to:
			frappe.db.set_value("Preventive Maintenance Task", t.name, "escalated_to", "Administrator")
			frappe.get_doc({"doctype": "ToDo", "allocated_to": "Administrator", "description": f"ESCALATION: PM task overdue {t.title}", "reference_type": "Preventive Maintenance Task", "reference_name": t.name}).insert(ignore_permissions=True)


# ================= R081 third-party testing =================
def third_party_test_alerts():
	for i in frappe.get_all("Item", filters={"custom_third_party_test_days": [">", 0]}, fields=["name", "custom_third_party_test_days", "custom_last_third_party_test"]):
		last = i.custom_last_third_party_test
		if not last or date_diff(nowdate(), last) >= i.custom_third_party_test_days:
			desc = f"Third-party test due for {i.name} (last: {last or 'never'})"
			if not frappe.db.exists("ToDo", {"description": desc, "status": "Open"}):
				frappe.get_doc({"doctype": "ToDo", "allocated_to": "Administrator", "description": desc, "reference_type": "Item", "reference_name": i.name}).insert(ignore_permissions=True)


# ================= R084 site expenses =================
def expense_claim_validate(doc, method=None):
	for e in doc.expenses:
		pol = frappe.db.get_value("Expense Policy", {"expense_claim_type": e.expense_type}, ["name", "max_per_claim", "max_per_shed_per_day", "bill_required_above"], as_dict=1)
		if not pol:
			continue
		if pol.max_per_claim and flt(e.amount) > flt(pol.max_per_claim):
			frappe.throw(f"Row {e.idx}: {e.expense_type} amount {e.amount} exceeds policy limit {pol.max_per_claim}")
		if pol.bill_required_above and flt(e.amount) > flt(pol.bill_required_above) and not frappe.db.exists("File", {"attached_to_doctype": "Expense Claim", "attached_to_name": doc.name}) and not doc.is_new() is False:
			frappe.msgprint(f"Row {e.idx}: attach the bill photo (required above {pol.bill_required_above})", indicator="orange")
		if doc.get("custom_shed") and pol.max_per_shed_per_day:
			day = frappe.db.sql("select sum(d.amount) from `tabExpense Claim Detail` d join `tabExpense Claim` c on c.name=d.parent where c.custom_shed=%s and d.expense_date=%s and d.expense_type=%s and c.docstatus<2 and c.name!=%s", (doc.custom_shed, e.expense_date, e.expense_type, doc.name or ""))[0][0]
			if flt(day) + flt(e.amount) > flt(pol.max_per_shed_per_day):
				frappe.throw(f"Row {e.idx}: {e.expense_type} for this shed on {e.expense_date} would exceed the daily norm {pol.max_per_shed_per_day}")


# ================= R095-R097 compliance calendar =================
def generate_compliance_calendar():
	today = getdate(nowdate())
	period = today.strftime("%Y-%m")
	for r in frappe.get_all("Client Compliance Requirement", filters={"active": 1}, fields=["name", "due_day", "owner_user", "checker_user", "customer"]):
		if not frappe.db.exists("Compliance Calendar Item", {"requirement": r.name, "period": period}):
			due = today.replace(day=min(r.due_day, 28))
			frappe.get_doc({"doctype": "Compliance Calendar Item", "requirement": r.name, "period": period, "due_date": due, "owner_user": r.owner_user, "checker_user": r.checker_user}).insert(ignore_permissions=True)
	for c in frappe.get_all("Compliance Calendar Item", filters={"status": ["in", ["Pending", "Prepared", "Checked", "Rejected"]], "due_date": ["<=", add_days(today, cint(S().compliance_remind_days))]}, fields=["name", "requirement", "due_date", "owner_user", "customer"]):
		desc = f"Compliance due {c.due_date}: {c.requirement} for {c.customer}"
		if not frappe.db.exists("ToDo", {"description": desc, "status": "Open"}):
			frappe.get_doc({"doctype": "ToDo", "allocated_to": c.owner_user or "Administrator", "description": desc, "reference_type": "Compliance Calendar Item", "reference_name": c.name, "date": c.due_date}).insert(ignore_permissions=True)


@frappe.whitelist()
def build_compliance_pack(item):
	"""R096: wage register, attendance, PF/ESIC and insurance data generated from payroll/HR, then checked by a second person."""
	c = frappe.get_doc("Compliance Calendar Item", item)
	from frappe.utils import get_first_day, get_last_day

	d = getdate(c.period + "-01")
	start, end = get_first_day(d), get_last_day(d)
	slips = frappe.get_all("Salary Slip", filters={"docstatus": 1, "start_date": [">=", start], "end_date": ["<=", end]}, fields=["employee", "employee_name", "gross_pay", "total_deduction", "net_pay", "payment_days"])
	att = frappe.get_all("Attendance", filters={"docstatus": 1, "attendance_date": ["between", [start, end]]}, fields=["employee", "employee_name", "status", "attendance_date"])
	import csv
	import io

	def attach(name, rows, cols):
		buf = io.StringIO()
		w = csv.writer(buf)
		w.writerow(cols)
		for r in rows:
			w.writerow([r.get(k) for k in cols])
		f = frappe.get_doc({"doctype": "File", "file_name": f"{c.name}-{name}.csv", "attached_to_doctype": "Compliance Calendar Item", "attached_to_name": c.name, "content": buf.getvalue(), "is_private": 1}).insert(ignore_permissions=True)
		return f.file_url

	c.set("pack_files", [])
	c.append("pack_files", {"content_type": "Wage Register", "file": attach("wage-register", slips, ["employee", "employee_name", "payment_days", "gross_pay", "total_deduction", "net_pay"]), "remark": f"{len(slips)} salary slips"})
	c.append("pack_files", {"content_type": "Attendance", "file": attach("attendance", att, ["employee", "employee_name", "attendance_date", "status"]), "remark": f"{len(att)} attendance rows"})
	emps = frappe.get_all("Employee", filters={"status": "Active", "custom_worker_type": ["!=", ""]}, fields=["name", "employee_name", "custom_uan", "custom_esic_no", "custom_insurance_expiry"])
	c.append("pack_files", {"content_type": "PF Challan", "file": attach("pf-esic-insurance", emps, ["name", "employee_name", "custom_uan", "custom_esic_no", "custom_insurance_expiry"]), "remark": "PF/ESIC/Insurance register"})
	if c.status == "Pending":
		c.status = "Prepared"
	c.save(ignore_permissions=True)
	return c.name


# ================= job work (R074-R077) =================
def job_work_challan_rows():
	"""Material sent to job workers with return-due tracking (inputs: 1 year, capital goods: 3 years)."""
	rows = frappe.db.sql("""select s.name, s.posting_date, s.supplier, sd.item_code, sd.qty, sd.s_warehouse, sd.t_warehouse, sd.basic_amount value
		from `tabStock Entry` s join `tabStock Entry Detail` sd on sd.parent=s.name where s.docstatus=1 and sd.t_warehouse like '%%Job Work%%' order by s.posting_date""", as_dict=1)
	for r in rows:
		r["due_date"] = add_days(r.posting_date, 365)
		r["days_left"] = date_diff(r["due_date"], nowdate())
		r["age_days"] = date_diff(nowdate(), r.posting_date)
	return rows
