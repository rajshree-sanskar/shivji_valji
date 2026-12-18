import frappe
from frappe.utils import add_days, add_months, getdate

from shivji_valji.setup.demo import OWNERS
from shivji_valji.setup.seed_common import *
from shivji_valji.setup.seed1 import FIRST, LAST


def sheds():
	return frappe.get_all("Shed", fields=["name", "customer", "plant", "area_sqft", "start_date", "end_date", "status", "sales_order", "product", "cost_center"], order_by="creation")


@safe("suppliers + purchase invoices")
def purchases():
	sups = []
	for nm, grp in (("Sai Scaffolding & Labour Contractors", "Services"), ("Mahalaxmi Transport Co", "Services"), ("Ganesh Crane Hire Services", "Services"), ("Anand Steel Traders", "Raw Material")):
		if not frappe.db.exists("Supplier", nm):
			frappe.get_doc({"doctype": "Supplier", "supplier_name": nm, "supplier_group": grp if frappe.db.exists("Supplier Group", grp) else "All Supplier Groups", "supplier_type": "Company", "gst_category": "Unregistered", "custom_approved_by": "Administrator"} if False else
				{"doctype": "Supplier", "supplier_name": nm, "supplier_group": grp if frappe.db.exists("Supplier Group", grp) else "All Supplier Groups", "supplier_type": "Company", "gst_category": "Unregistered"}).insert()
		sups.append(nm)
	items = [("SVC-LAB-001", sups[0], 38000, 160000), ("SVC-TRN-001", sups[1], 12000, 70000), ("SVC-EQP-001", sups[2], 9000, 55000)]
	n = 0
	for sh in sheds():
		if frappe.db.count("Purchase Invoice", {"custom_shed": sh.name}) > 1 or not sh.start_date or not sh.cost_center:
			continue
		for k in range(R.randint(2, 5)):
			item, sup, lo, hi = items[(k + hash(sh.name)) % 3]
			d = add_days(getdate(sh.start_date), 5 + 30 * k)
			if d > TODAY:
				break
			try:
				amt = round(R.uniform(lo, hi) * (sh.area_sqft or 5000) / 10000, -2) or lo
				pi = frappe.get_doc({"doctype": "Purchase Invoice", "supplier": sup, "company": CO, "posting_date": d, "set_posting_time": 1, "bill_no": f"BILL-{R.randint(1000, 99999)}", "bill_date": d, "due_date": add_days(d, 30),
					"custom_shed": sh.name, "items": [{"item_code": item, "qty": 1, "rate": amt, "cost_center": sh.cost_center}]})
				pi.flags.ignore_mandatory = True
				pi.insert(); pi.submit(); n += 1
				if (TODAY - d).days > 35 and R.random() < 0.7:
					from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
					pe = get_payment_entry("Purchase Invoice", pi.name); pe.posting_date = add_days(d, R.randint(20, 40)); pe.reference_no = f"NEFT{R.randint(10**8, 10**9)}"; pe.reference_date = pe.posting_date
					if getdate(pe.posting_date) > TODAY: pe.posting_date = pe.reference_date = TODAY
					pe.insert(); pe.submit(); frappe.db.set_value("Payment Entry", pe.name, "workflow_state", "Approved")
				frappe.db.commit()
			except Exception as e:
				frappe.db.rollback(); print("  PI skip", sh.name, str(e)[:120])
	return n


@safe("site daily reports (labour JEs) + visits + diaries + issues")
def site_ops():
	emps = frappe.get_all("Employee", filters={"custom_worker_type": ["in", ["Daily Wage", "Output Based"]], "status": "Active", "custom_id_number": ["!=", ""], "bank_ac_no": ["!=", ""], "custom_uan": ["!=", ""], "custom_esic_no": ["!=", ""], "image": ["!=", ""], "custom_medical_expiry": [">", TODAY]}, pluck="name")
	live = [s for s in sheds() if s.status in ("Live", "Extension") and s.start_date]
	n = v = dd = iss = 0
	for si, sh in enumerate(live):
		crew = emps[(si * 3) % len(emps):][:5] or emps[:5]
		for k in range(1, 28, 2):
			d = add_days(TODAY, -k)
			if d < getdate(sh.start_date) or d.weekday() == 6 or frappe.db.exists("Site Daily Report", {"shed": sh.name, "report_date": d}):
				continue
			try:
				r = frappe.get_doc({"doctype": "Site Daily Report", "shed": sh.name, "customer": sh.customer, "report_date": d, "supervisor": OWNERS[si % 3], "progress_basis": "Area (sq ft)", "area_done_today": R.randint(200, 900),
					"stage": R.choice(["Mobilisation", "Erection", "Anchoring", "Maintenance", "Maintenance"]), "percent_complete": min(100, 20 + k), "headcount": len(crew), "remarks": R.choice(["Work on schedule", "Rain delay of 2 hrs", "Material received", "Client inspection done"]),
					"crew": [{"employee": e, "present": 1 if R.random() > 0.1 else 0, "shed": sh.name} for e in crew]})
				r.insert(); r.submit(); n += 1
				backdate("Site Daily Report", r.name, f"{d} 18:00:00")
			except Exception as e:
				frappe.db.rollback(); print("  SDR skip", str(e)[:100]); break
		for k in range(6):
			d = add_days(TODAY, -R.randint(1, 40))
			frappe.get_doc({"doctype": "Site Visit Log", "user": OWNERS[si % 3], "check_in": d, "shed": sh.name, "plant": sh.plant, "purpose": R.choice(["Survey", "Progress Check", "Measurement", "Quality Audit", "Collection Visit"]),
				"latitude": 19.0, "longitude": 73.0, "check_out": d, "notes": "Routine visit"}).insert(); v += 1
			frappe.get_doc({"doctype": "Site Diary Entry", "shed": sh.name, "logged_at": d, "logged_by": OWNERS[si % 3], "activity": R.choice(["Roof sheet fixing", "Truss alignment", "Anchor checks", "Tarpaulin welding", "Housekeeping"])}).insert(); dd += 1
		if R.random() < 0.6:
			frappe.get_doc({"doctype": "Site Issue", "shed": sh.name, "title": R.choice(["Loose anchor bolts", "Torn tarpaulin panel", "Water ponding on roof", "Gate access delay"]), "severity": R.choice(["Minor", "Major", "Critical"]),
				"status": R.choice(["Open", "In Progress", "Closed"]), "target_date": add_days(TODAY, R.randint(-5, 14)), "description": "Raised during site inspection", "closure_note": "Rectified on site", "closed_on": TODAY}).insert(); iss += 1
		frappe.db.commit()
	return f"SDR+{n} visits+{v} diary+{dd} issues+{iss}"


@safe("ops misc")
def misc():
	ss = sheds(); c = {}
	def mk(key, d):
		try:
			frappe.get_doc(d).insert(); frappe.db.commit(); c[key] = c.get(key, 0) + 1
		except Exception as e:
			frappe.db.rollback(); c["err_" + key] = str(e)[:90]
	vt = ["Tempo", "14 ft Truck", "20 ft Truck", "32 ft MXL", "Trailer"]
	locs = ["Bhiwandi Yard", "Taloja Yard", "Chakan Yard"]
	for i in range(14):
		s = R.choice(ss); d = add_days(TODAY, -R.randint(1, 120))
		mk("trips", {"doctype": "Transport Trip", "trip_date": d, "from_location": R.choice(locs), "to_location": s.plant or "Site", "vehicle_type": R.choice(vt), "distance_km": R.randint(40, 900), "shed": s.name,
			"selected_transporter": "Mahalaxmi Transport Co", "selected_rate": R.randint(9, 60) * 1000, "vehicle_no": f"MH{R.randint(10, 49)}AB{R.randint(1000, 9999)}", "status": "Delivered" if i % 4 else "In Transit",
			"quotes": [{"transporter": "Mahalaxmi Transport Co", "rate": R.randint(9, 60) * 1000, "selected": 1}, {"transporter": "Local Carrier", "rate": R.randint(10, 65) * 1000}]})
	emps = frappe.get_all("Employee", pluck="name"); mats = ["MAT-SER-001", "MAT-BLK-001", "MAT-BLK-002", "MAT-BLK-003"]
	for i in range(28):
		d = add_days(TODAY, -R.randint(1, 60)); done = add_days(d, R.randint(1, 5))
		mk("wlogs", {"doctype": "Warehouse Work Log", "work_date": d, "activity": R.choice(["Loading", "Sorting", "Repair", "Refurbishment", "Unloading"]), "worker": R.choice(emps), "item": R.choice(mats), "qty": R.randint(10, 400),
			"started_at": d, "completed_at": done, "returned_on": d, "ready_for_dispatch_on": done, "turnaround_days": (done - d).days})
	for i in range(22):
		mk("upkeep", {"doctype": "Material Upkeep Entry", "item": R.choice(mats), "shed": R.choice(ss).name, "cycle_no": R.randint(1, 4), "upkeep_type": R.choice(["Refurbishment", "Repair", "Cleaning", "Storage", "Handling"]),
			"qty": R.randint(5, 200), "cost": R.randint(8, 90) * 100, "entry_date": add_days(TODAY, -R.randint(1, 150))})
	for i in range(18):
		s = R.choice(ss); st = R.choice(["Open", "In Progress", "Overdue"])
		mk("pm", {"doctype": "Preventive Maintenance Task", "target_type": "Shed", "shed": s.name, "title": R.choice(["Anchor bolt torque check", "Roof sheet inspection", "Tarpaulin seam inspection", "Drainage clearing", "Earthing check"]) + f" #{i}",
			"due_date": add_days(TODAY, R.randint(-30, 25)), "status": st, "completed_on": add_days(TODAY, -R.randint(1, 20)) if st == "Completed" else None})
	for i in range(8):
		s = R.choice(ss)
		mk("joint", {"doctype": "Joint Measurement", "shed": s.name, "sales_order": s.sales_order, "customer": s.customer, "period_from": add_days(TODAY, -60 + i), "period_to": add_days(TODAY, -30 + i), "measured_area": (s.area_sqft or 5000) * R.choice([0.95, 1, 1.02]),
			"supervisor": OWNERS[i % 3], "client_rep": f"{R.choice(FIRST)} {R.choice(LAST)}"})
	for i in range(10):
		s = R.choice(ss)
		mk("flags", {"doctype": "Billing Flag", "shed": s.name, "sales_order": s.sales_order, "flag_type": R.choice(["Extra Area", "Billable Repair", "Transport", "Mob/Demob", "Extra Work"]), "description": "Flagged from site report", "estimated_amount": R.randint(5, 80) * 1000, "status": R.choice(["Open", "Open", "Billed", "Waived"])})
	for i in range(6):
		s = R.choice(ss)
		mk("docs", {"doctype": "Site Document", "doc_type": R.choice(["Work Completion Certificate", "Handover Certificate", "Balance Material Note", "Repair Certificate"]), "shed": s.name, "customer": s.customer, "status": R.choice(["Draft", "Sent for Signature", "Draft"]), "client_signatory": f"{R.choice(FIRST)} {R.choice(LAST)}"})
	return c


@safe("finance & CRM misc")
def finance_crm():
	c = {}
	def mk(key, d):
		try:
			frappe.get_doc(d).insert(); frappe.db.commit(); c[key] = c.get(key, 0) + 1
		except Exception as e:
			frappe.db.rollback(); c["err_" + key] = str(e)[:90]
	inv = frappe.get_all("Sales Invoice", filters={"docstatus": 1, "outstanding_amount": [">", 0], "is_return": 0}, fields=["name", "customer", "outstanding_amount"], limit=40)
	for i, s in enumerate(inv[:14]):
		st = ["Open", "Kept", "Broken", "Rescheduled"][i % 4]
		mk("ptp", {"doctype": "Promise to Pay", "sales_invoice": s.name, "customer": s.customer, "promised_date": add_days(TODAY, R.randint(-20, 20)), "promised_amount": round(s.outstanding_amount * R.choice([0.5, 1]), 2), "promised_by": f"{R.choice(FIRST)} {R.choice(LAST)}", "status": st, "escalated": 1 if st == "Broken" else 0})
	custs = frappe.get_all("Customer", filters={"customer_group": "Legal Entity"}, pluck="name")
	for i in range(10):
		cu = custs[i]; p = frappe.get_all("Client Plant", filters={"customer": cu}, pluck="name")
		won = i % 3 != 0
		mk("auction", {"doctype": "Reverse Auction", "customer": cu, "plant": p[0] if p else None, "product": R.choice(["SHD-TMP-001", "SHD-TMP-004", "SHD-PRM-002"]), "auction_date": add_days(TODAY, -R.randint(5, 150)), "status": "Completed",
			"floor_price": 9, "target_price": 11.5, "result": "Won" if won else "Lost", "bid_decision": "Bid", "winner": "Shivji Valji" if won else "Competitor A", "final_l1_price": round(R.uniform(9.2, 11), 2),
			"rounds": [{"round_no": 1, "our_bid": 12.5, "our_rank": "3", "l1_price": 11.2, "l1_bidder": "Competitor A"}, {"round_no": 2, "our_bid": 10.9, "our_rank": "1" if won else "2", "l1_price": 10.7 if not won else 10.9, "l1_bidder": "Competitor A"}]})
	for i, cu in enumerate(custs[:12]):
		if not frappe.db.exists("Account Plan", {"customer": cu, "plan_year": "2026-27"}):
			mk("plans", {"doctype": "Account Plan", "customer": cu, "plan_year": "2026-27", "relationship_owner": OWNERS[i % 3], "objectives": "Grow share of temporary-shed spend; convert to multi-site contract.", "risks": "Price pressure from L1 competitors", "actions": "Quarterly business review; site audit"})
	for i in range(8):
		mk("meetings", {"doctype": "Meeting", "title": ["Weekly Ops Review", "Collections Review", "Monthly MIS Review", "Client QBR"][i % 4] + f" {i + 1}", "meeting_date": add_days(TODAY, -7 * i), "attendees": "Operations, Finance, Sales", "minutes": "Reviewed progress, receivables and renewals.",
			"actions": [{"action": "Follow up on overdue invoices", "owner_user": "Administrator", "due_date": add_days(TODAY, 7 - 7 * i)}]})
	for m in range(0, 7):
		per = add_months(TODAY.replace(day=1), -m).strftime("%Y-%m")
		if not frappe.db.exists("MIS Target", {"period": per}):
			mk("mis", {"doctype": "MIS Target", "period": per, "company": CO, "revenue_target": 2500000 + m * 120000, "margin_target_pct": 32, "utilisation_target_pct": 80})
		if m > 0 and not frappe.db.exists("Month Close", per):
			mk("monthclose", {"doctype": "Month Close", "period": per, "company": CO, "status": "Closed" if m > 1 else "Open", "percent_done": 100 if m > 1 else 60,
				"tasks": [{"task": t, "status": "Done" if m > 1 else ("Done" if j < 3 else "Open"), "deadline_day": 3 + j} for j, t in enumerate(["Post accruals", "Reconcile bank", "Review unbilled revenue", "Lock attendance", "Publish MIS"])]})
	for nm, dl, ren, nb in (("Base", 15, 80, 40000), ("Pessimistic", 35, 60, 15000), ("Optimistic", 8, 92, 70000), ("Slow collections", 50, 80, 40000)):
		if not frappe.db.exists("Forecast Scenario", nm):
			mk("fc", {"doctype": "Forecast Scenario", "scenario_name": nm, "collection_delay_days": dl, "renewal_rate_pct": ren, "new_business_sqft_per_month": nb, "new_business_rate": 11, "monthly_overheads": 450000})
	reqs = frappe.get_all("Client Compliance Requirement", pluck="name")
	for i in range(24):
		if not reqs: break
		cu = custs[i % len(custs)]; pl = frappe.get_all("Client Plant", filters={"customer": cu}, pluck="name")
		due = add_days(TODAY, -R.randint(-15, 120))
		st = R.choice(["Accepted", "Accepted", "Submitted", "Checked", "Prepared", "Pending", "Rejected"])
		mk("calendar", {"doctype": "Compliance Calendar Item", "requirement": reqs[i % len(reqs)], "customer": cu, "plant": pl[0] if pl else None, "period": due.strftime("%b %Y"), "due_date": due, "owner_user": "Administrator", "checker_user": "sales.owner1@shivji-poc.local", "status": st,
			"submitted_on": add_days(due, -R.randint(0, 3)) if st in ("Accepted", "Submitted") else None})
	for i in range(22):
		cu = custs[i % len(custs)]
		try:
			cl = frappe.get_doc({"doctype": "Call Log", "id": f"SEED-CALL-{i}", "from": f"+9198{R.randint(10000000, 99999999)}", "to": "+912240001234", "type": R.choice(["Incoming", "Outgoing"]), "status": R.choice(["Completed", "Completed", "No Answer", "Busy"]),
				"duration": R.randint(30, 600), "customer": cu, "start_time": f"{add_days(TODAY, -R.randint(1, 30))} 1{R.randint(0, 7)}:15:00", "summary": R.choice(["Discussed renewal", "Payment follow-up", "New enquiry", "Site access query"]),
				"links": [{"link_doctype": "Customer", "link_name": cu}]})
			cl.insert(); frappe.db.commit(); c["calls"] = c.get("calls", 0) + 1
		except Exception as e:
			frappe.db.rollback(); c["err_calls"] = str(e)[:90]
	return c


def run():
	misc(); finance_crm()
