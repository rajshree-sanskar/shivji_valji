import frappe
from frappe.utils import add_days, add_months, getdate, get_first_day, get_last_day

from shivji_valji.setup.demo import OWNERS
from shivji_valji.setup.seed1 import FIRST, LAST
from shivji_valji.setup.seed_common import *

ERR = {}


def mk(key, d, submit=False, post=None):
	d = dict(d)
	try:
		doc = frappe.get_doc(d)
		doc.flags.ignore_mandatory = True
		doc.insert()
		if submit:
			doc.submit()
		if post:
			post(doc)
		frappe.db.commit()
		return doc
	except Exception as e:
		frappe.db.rollback()
		ERR.setdefault(key, str(e)[:130])


def sheds(**f):
	return frappe.get_all("Shed", filters=f, fields=["name", "customer", "plant", "product", "area_sqft", "start_date", "end_date", "status", "sales_order", "monthly_rate_psf", "cost_center"], order_by="creation")


@safe("stock: transfers, in-transit, job work")
def stock():
	if not frappe.db.exists("Fiscal Year", "2025-2026"):
		frappe.get_doc({"doctype": "Fiscal Year", "year": "2025-2026", "year_start_date": "2025-04-01", "year_end_date": "2026-03-31", "companies": [{"company": CO}]}).insert()
		frappe.db.commit()
	n = {}
	live = sheds(status=["in", ["Live", "Extension"]])
	mats = ["MAT-BLK-001", "MAT-BLK-002", "MAT-BLK-003", "MAT-SER-001"]
	for m, q, r in (("MAT-BLK-001", 3000, 180), ("MAT-BLK-002", 6000, 95), ("MAT-BLK-003", 2500, 420), ("MAT-SER-001", 200, 38000)):
		if mk("receipt", {"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "company": CO, "posting_date": getdate("2025-06-01"), "set_posting_time": 1, "to_warehouse": "Yard - SVS",
				"items": [{"item_code": m, "qty": q, "t_warehouse": "Yard - SVS", "basic_rate": r}]}, submit=True):
			n["receipt"] = n.get("receipt", 0) + 1
	def te(key, src, tgt, item, qty, d, extra=None):
		doc = {"doctype": "Stock Entry", "stock_entry_type": "Material Transfer", "company": CO, "posting_date": d, "set_posting_time": 1, "from_warehouse": src, "to_warehouse": tgt,
			"items": [{"item_code": item, "qty": qty, "s_warehouse": src, "t_warehouse": tgt, "basic_rate": 0, "allow_zero_valuation_rate": 1}]}
		doc.update(extra or {})
		if mk(key, doc, submit=True):
			n[key] = n.get(key, 0) + 1
	for i, s in enumerate(live[:14]):
		te("site_issue", "Yard - SVS", f"Site {s.name} - SVS", mats[i % 3], R.choice([40, 60, 80, 120]), add_days(TODAY, -R.randint(8, 90)), {"custom_shed": s.name})
	for i in range(7):
		s = live[i]
		te("in_transit", "Yard - SVS", "Goods In Transit - SVS", mats[i % 4], R.choice([30, 50, 70]), add_days(TODAY, -R.randint(0, 6)),
			{"custom_shed": s.name, "custom_vehicle_no": f"MH{R.randint(10, 49)}AB{R.randint(1000, 9999)}", "custom_lr_no": f"LR{R.randint(10000, 99999)}", "custom_eta": add_days(TODAY, R.randint(0, 3))})
	for i in range(6):
		te("job_work", "Yard - SVS", ["Job Work - Patil Refurbishers - SVS", "Job Work - Sharma Fabricators - SVS"][i % 2], mats[(i + 1) % 4], R.choice([20, 35, 50]), add_days(TODAY, -R.choice([20, 120, 250, 330, 360, 400])))
	return n


@safe("purchases: grouped items + material bills")
def spend():
	for g in ("Labour Contracting", "Logistics", "Equipment Hire"):
		if not frappe.db.exists("Item Group", g):
			frappe.get_doc({"doctype": "Item Group", "item_group_name": g, "parent_item_group": "Services", "is_group": 0}).insert()
	for code, g in (("SVC-LAB-001", "Labour Contracting"), ("SVC-TRN-001", "Logistics"), ("SVC-EQP-001", "Equipment Hire")):
		frappe.db.set_value("Item", code, "item_group", g)
	frappe.db.set_single_value("Shivji Valji Settings", "po_required_above", 5000000)
	frappe.db.commit()
	n = 0
	for i in range(10):
		item = ["MAT-BLK-001", "MAT-BLK-002", "MAT-BLK-003", "MAT-SER-001"][i % 4]
		d = add_days(TODAY, -R.randint(10, 150))
		if mk("mat_pi", {"doctype": "Purchase Invoice", "supplier": "Anand Steel Traders", "company": CO, "posting_date": d, "set_posting_time": 1, "bill_no": f"AST-{R.randint(1000, 9999)}", "bill_date": d, "update_stock": 1,
			"items": [{"item_code": item, "qty": R.choice([100, 200, 400]), "rate": {"MAT-BLK-001": 180, "MAT-BLK-002": 95, "MAT-BLK-003": 420, "MAT-SER-001": 38000}[item], "warehouse": "Yard - SVS"}]}, submit=True):
			n += 1
	frappe.db.set_single_value("Shivji Valji Settings", "po_required_above", 50000)
	return n


@safe("billing exceptions: cancel last-month unpaid rent invoices")
def leakage():
	d = add_months(TODAY, -1); ps = get_first_day(d); pe = get_last_day(d)
	inv = frappe.get_all("Sales Invoice", filters={"docstatus": 1, "custom_charge_type": "Rent", "custom_bill_from": ["between", [ps, pe]], "outstanding_amount": [">", 0]}, pluck="name", limit=6)
	c = 0
	for nm in inv:
		try:
			frappe.get_doc("Sales Invoice", nm).cancel(); frappe.db.commit(); c += 1
		except Exception as e:
			frappe.db.rollback(); ERR["cancel"] = str(e)[:100]
	return c


@safe("compliance rejections")
def rejections():
	n = 0
	for ci in frappe.get_all("Compliance Calendar Item", fields=["name"], limit=14):
		try:
			d = frappe.get_doc("Compliance Calendar Item", ci.name)
			d.status = "Rejected" if n % 2 == 0 else d.status
			d.append("rejections", {"rejected_on": add_days(TODAY, -R.randint(2, 60)), "reason": R.choice(["Incorrect PF challan period", "Medical certificate expired", "Signature missing on ESIC form", "Wrong GST invoice reference"]),
				"action_taken": R.choice(["Resubmitted with corrected document", "Awaiting corrected file", "Escalated to client HR"]), "resubmitted_on": add_days(TODAY, -1) if n % 3 == 0 else None})
			d.flags.ignore_validate = True
			d.save(); frappe.db.commit(); n += 1
		except Exception as e:
			frappe.db.rollback(); ERR["rej"] = str(e)[:120]
	return n


@safe("governance + site docs")
def governance():
	n = {}
	def c(k, r):
		if r: n[k] = n.get(k, 0) + 1
	ss = sheds(); live = [s for s in ss if s.status in ("Live", "Extension")]
	for off in (3, 2, 1):
		first = get_first_day(add_months(TODAY, -off))
		c("lock", mk("lock", {"doctype": "Attendance Lock", "from_date": first, "to_date": get_last_day(first), "company": CO, "locked_by": "Administrator", "reason": "Payroll processed"}))
	for i, ref in enumerate(frappe.get_all("Payment Entry", pluck="name", limit=6)):
		c("viol", mk("viol", {"doctype": "Authority Violation", "reference_doctype": "Payment Entry", "reference_name": ref, "user": OWNERS[i % 3] if OWNERS[i % 3] != "administrator" else "Administrator", "amount": R.randint(5, 40) * 100000,
			"required_role": "Accounts Manager", "detail": "Amount above approver band - escalated", "detected_on": add_days(TODAY, -R.randint(1, 60))}))
	for s in live[:14]:
		c("bench", mk("bench", {"doctype": "Costing Benchmark", "product": s.product, "plant": s.plant, "source_shed": s.name, "area_sqft": s.area_sqft, "actual_cost_psf_pm": round(R.uniform(3, 9), 2), "margin_pct": round(R.uniform(18, 48), 1)}))
	mats = ["MAT-BLK-001", "MAT-BLK-002", "MAT-BLK-003"]
	for i, s in enumerate(ss[:8]):
		lines = []
		for m in mats:
			dq = R.choice([100, 200]); iss = dq + R.choice([0, 0, 10]); ret = iss - R.choice([0, 5, 12, 20]); cons = iss - ret
			lines.append({"item": m, "design_qty": dq, "issued_qty": iss, "returned_qty": ret, "consumed_qty": cons, "variance_qty": cons - 0, "rate": 120, "variance_value": (cons) * 120 * (0.1 if i % 3 == 0 else 0)})
		c("recon", mk("recon", {"doctype": "Material Reconciliation", "shed": s.name, "customer": s.customer, "lines": lines, "total_variance_value": sum(l["variance_value"] for l in lines), "variance_signoff_note": "Variance within tolerance - signed", "signed_off_by": "Administrator"}))
	for i, s in enumerate(ss[:6]):
		rev = (s.area_sqft or 0) * (s.monthly_rate_psf or 0) * 4; bud = rev * .62; act = bud * R.choice([.92, 1.0, 1.08, 1.15])
		c("scr", mk("scr", {"doctype": "Shed Closure Review", "shed": s.name, "customer": s.customer, "product": s.product, "area_sqft": s.area_sqft, "months_live": R.randint(3, 10), "budget_cost": bud, "actual_cost": act, "variance": act - bud,
			"actual_cost_psf_pm": round(act / max(s.area_sqft, 1) / 4, 2), "actual_revenue": rev, "margin_pct": round((rev - act) / max(rev, 1) * 100, 1), "variance_reasons": "Rain delay and extra anchoring labour", "lessons": "Pre-order tarpaulin; add 5% buffer for monsoon sites", "fed_back": i % 2}))
	emps = frappe.get_all("Employee", pluck="name")
	for i, s in enumerate(ss[:5]):
		c("dismantle", mk("dismantle", {"doctype": "Dismantling Plan", "shed": s.name, "customer": s.customer, "planned_start": add_days(TODAY, -R.randint(2, 25) + i * 8), "planned_end": add_days(TODAY, 4 + i * 8), "status": ["Planned", "In Progress", "Material Returned", "Material Returned", "Material Returned"][i],
			"crew_size": R.randint(6, 14), "crew_lead": R.choice(emps), "transport_vehicles": "2 x 20 ft truck", "returns": [{"item": "MAT-BLK-001", "expected_qty": 100, "returned_qty": 92, "warehouse": "Yard - SVS"}, {"item": "MAT-BLK-002", "expected_qty": 200, "returned_qty": 188, "warehouse": "Yard - SVS"}]}))
	pis = frappe.get_all("Sales Invoice", filters={"docstatus": 1}, fields=["name", "customer", "grand_total"], limit=30)
	for area in ("Billing", "Payments", "Billing"):
		smp = R.sample(pis, 6)
		c("audit", mk("audit", {"doctype": "Internal Audit Sample", "area": area, "period_from": add_months(TODAY, -3), "period_to": TODAY, "sample_size": 6, "auditor": "Administrator", "summary": "Random sample - 1 issue noted",
			"lines": [{"ref_doctype": "Sales Invoice", "ref_name": p.name, "party": p.customer, "amount": p.grand_total, "result": "Issue" if j == 2 else "OK", "finding": "Portal acknowledgement not attached" if j == 2 else ""} for j, p in enumerate(smp)]}))
	for i in range(6):
		s = live[i]
		c("alloc", mk("alloc", {"doctype": "Site Cost Allocation", "plant": s.plant, "posting_date": add_days(TODAY, -R.randint(5, 80)), "amount": R.randint(2, 9) * 10000, "expense_account": "Site Labour Cost - SVS", "paid_from": "Bank Account - SVS", "basis": "Area",
			"description": "Shared plant security and water charges", "lines": [{"shed": x.name, "area_sqft": x.area_sqft, "share_pct": 50, "amount": 0} for x in live if x.plant == s.plant][:2] or [{"shed": s.name, "area_sqft": s.area_sqft, "share_pct": 100, "amount": 0}]}))
	for i in range(10):
		c("sync", mk("sync", {"doctype": "Site Sync Log", "client_id": f"PWA-{R.randint(10**6, 10**7)}", "kind": R.choice(["daily_report", "diary", "issue", "visit"]), "ref": f"SYNC-{i}"}))
	piece = [e for e in frappe.get_all("Employee", filters={"custom_worker_type": "Output Based"}, pluck="name")] or emps[:2]
	for i in range(24):
		q = R.randint(30, 150); r = R.choice([8, 12, 15])
		c("output", mk("output", {"doctype": "Worker Output Entry", "employee": R.choice(piece), "shed": R.choice(live).name, "work_date": add_days(TODAY, -R.randint(1, 40)), "output_qty": q, "uom": "Nos", "rate_per_unit": r, "amount": q * r}))
	return n


@safe("sales-side docs: extensions, early start, handover, gate pass, checklists, AI")
def sales_docs():
	n = {}
	def c(k, r):
		if r: n[k] = n.get(k, 0) + 1
	live = sheds(status=["in", ["Live", "Extension"]])
	for i, s in enumerate(live[:9]):
		dec = ["Extend", "Rollover (new PO)", "Dismantle"][i % 3]
		c("ext", mk("ext", {"doctype": "Shed Extension", "shed": s.name, "customer": s.customer, "plant": s.plant, "decision": dec, "decided_on": add_days(TODAY, -R.randint(1, 30)), "current_end_date": s.end_date, "new_end_date": add_months(getdate(s.end_date), 3) if dec != "Dismantle" else None,
			"current_rate": s.monthly_rate_psf, "suggested_rate": round((s.monthly_rate_psf or 8) * 1.05, 2), "agreed_rate": round((s.monthly_rate_psf or 8) * 1.04, 2), "po_status": ["Requested", "Received", "Approved"][i % 3], "remarks": "Client confirmed on call"}))
	sos = frappe.get_all("Sales Order", filters={"docstatus": 1}, fields=["name", "customer", "custom_plant", "custom_contract_start", "custom_contract_end"], limit=40)
	for i, so in enumerate(sos[:12]):
		if not frappe.db.exists("Handover Pack", {"sales_order": so.name}):
			c("hp", mk("hp", {"doctype": "Handover Pack", "sales_order": so.name, "customer": so.customer, "plant": so.custom_plant, "start_date": so.custom_contract_start, "end_date": so.custom_contract_end, "scope": "Supply, erect, maintain and dismantle as per PO",
				"payment_milestones": "20% advance, monthly rent, 10% on completion", "site_access": "Gate pass via client security", "compliance_needs": "PF/ESIC challan, medical fitness", "special_commitments": "48-hr repair SLA", "ops_signoff_by": "Administrator", "ops_signoff_on": add_days(TODAY, -R.randint(5, 90)), "signoff_done": 1 if i % 4 else 0}))
	for i, so in enumerate(sos[:8]):
		so_doc = frappe.db.get_value("Sales Order", so.name, ["customer"])
		c("esa", mk("esa", {"doctype": "Early Start Approval", "sales_order": so.name, "customer": so.customer, "reason": "Client monsoon deadline - PO signature pending", "risk_value": R.randint(3, 25) * 100000, "workflow_state": "Pending"}, post=(lambda d, st=["Pending", "Approved", "Rejected"][i % 3]: frappe.db.set_value("Early Start Approval", d.name, {"workflow_state": st, "approved_by": "Administrator" if st == "Approved" else None}))))
	good = frappe.get_all("Employee", filters={"custom_id_number": ["!=", ""], "bank_ac_no": ["!=", ""], "custom_uan": ["!=", ""], "custom_esic_no": ["!=", ""], "image": ["!=", ""], "custom_medical_expiry": [">", TODAY]}, fields=["name", "employee_name", "custom_id_number"])
	for i, s in enumerate(live[:8]):
		w = R.sample(good, min(4, len(good)))
		c("gp", mk("gp", {"doctype": "Gate Pass", "customer": s.customer, "plant": s.plant, "shed": s.name, "valid_from": add_days(TODAY, -10), "valid_to": add_days(TODAY, 80), "status": ["Draft", "Ready", "Submitted to Client", "Issued"][i % 4],
			"required_docs": "ID, medical, insurance", "workers": [{"employee": e.name, "employee_name": e.employee_name, "file_status": "Complete", "id_number": e.custom_id_number} for e in w]}))
	for i, s in enumerate(live[:14]):
		t = ["Erection", "Anchoring", "Handover", "Dismantling", "Audit Visit"][i % 5]
		items = frappe.get_all("Site Checklist Template Item", filters={"parent": t}, fields=["check", "critical"])
		c("chk", mk("chk", {"doctype": "Site Checklist", "shed": s.name, "template": t, "checked_on": add_days(TODAY, -R.randint(1, 50)), "checked_by": "Administrator", "issues_raised": 0,
			"results": [{"check": x.check, "critical": x.critical, "result": R.choice(["OK", "OK", "OK", "Not OK"])} for x in items]}))
	for i, k in enumerate(["RFQ", "Customer PO", "Supplier Bill", "Bank Narration", "RFQ", "Customer PO"]):
		c("aix", mk("aix", {"doctype": "AI Extraction", "doc_kind": k, "source_text": "Need 12000 sq ft PEB shed for 8 months at Pune plant. Payment 45 days. Liquidated damages 0.5%/week." if k == "RFQ" else "PO 4500123 - Rent 12.5/sqft/month, 45 day credit",
			"status": ["Extracted", "Reviewed", "Draft", "Error", "Extracted", "Reviewed"][i], "extracted_json": '{"area_sqft": 12000, "months": 8}', "risk_clauses": "Liquidated damages; 45-day payment" , "model_used": "template-fallback", "reviewed_by": "Administrator" if i % 2 else None}))
	return n


@safe("payment runs")
def payment_runs():
	n = 0
	pis = frappe.get_all("Purchase Invoice", filters={"docstatus": 1, "outstanding_amount": [">", 0]}, fields=["name", "supplier", "outstanding_amount"], limit=40)
	for i in range(4):
		part = pis[i * 5:(i + 1) * 5]
		if not part: break
		if mk("prun", {"doctype": "Payment Run", "run_date": add_days(TODAY, -i * 14), "bank_account": "SVS Current Account - HDFC Bank (Demo)", "company": CO, "status": ["Draft", "Approved", "File Generated", "Paid"][i], "total": sum(p.outstanding_amount for p in part),
			"lines": [{"purchase_invoice": p.name, "supplier": p.supplier, "amount": p.outstanding_amount, "mode": R.choice(["NEFT", "RTGS"])} for p in part]}):
			n += 1
	return n


def run():
	stock()
	for k, v in ERR.items():
		print("ERR", k, v)


def restore():
	import json
	for r in ("Billing Exceptions", "Spend Analysis"):
		frappe.db.set_value("Report", r, "disabled", 0)
	for ws, r in (("Billing and Collections", "Billing Exceptions"), ("Stores and Logistics", "Spend Analysis")):
		d = frappe.get_doc("Workspace", ws)
		if not any(s.link_to == r for s in d.shortcuts):
			d.append("shortcuts", {"label": r, "type": "Report", "link_to": r, "is_query_report": 1})
			c = json.loads(d.content); c.append({"id": "s_" + frappe.scrub(r), "type": "shortcut", "data": {"shortcut_name": r, "col": 3}}); d.content = json.dumps(c)
			d.save(ignore_permissions=True)
	frappe.db.commit()
