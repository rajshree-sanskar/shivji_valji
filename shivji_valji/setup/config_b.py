"""Operational demo data for the new modules + print formats, dashboards (idempotent)."""
import json

import frappe
from frappe.utils import add_days, add_months, getdate, nowdate

from shivji_valji.setup.config_a import AB, CO, RESULTS, step

TODAY = getdate(nowdate())
SIG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
GEO = {"Mumbai": (19.076, 72.8777), "Pune": (18.5204, 73.8567), "Khopoli": (18.7866, 73.3447), "Navi Mumbai": (19.033, 73.0297), "Taloja": (19.0733, 73.1208), "Jamnagar": (22.4707, 70.0577), "Dahej": (21.7, 72.55),
	"Mundra": (22.8394, 69.7219), "Surat": (21.1702, 72.8311), "Mithapur": (22.4167, 69.0167), "Toranagallu": (15.1757, 76.6554), "Dolvi": (18.7167, 73.0333), "Roorkee": (29.8543, 77.888), "Athani": (16.7258, 75.0644), "Kota": (25.2138, 75.8648),
	"Nashik": (19.9975, 73.7898), "Ahmedabad": (23.0225, 72.5714), "Hyderabad": (17.385, 78.4867), "Kolhapur": (16.705, 74.2433), "Chennai": (13.0827, 80.2707), "Bhopal": (23.2599, 77.4126)}


@step
def geo_and_clusters():
	for p in frappe.get_all("Client Plant", fields=["name", "city"]):
		g = GEO.get(p.city)
		if g:
			frappe.db.set_value("Client Plant", p.name, {"latitude": g[0], "longitude": g[1]})
	for l in frappe.get_all("Lead", fields=["name", "city"]):
		g = GEO.get(l.city)
		if g:
			frappe.db.set_value("Lead", l.name, {"custom_latitude": g[0], "custom_longitude": g[1]})
	for s in frappe.get_all("Shed", fields=["name", "plant"]):
		g = frappe.db.get_value("Client Plant", s.plant, ["latitude", "longitude"])
		if g and g[0]:
			frappe.db.set_value("Shed", s.name, {"latitude": g[0], "longitude": g[1]})
	for n, st, ind, la, ln, pr in (("Chakan MIDC", "Maharashtra", "Manufacturing", 18.76, 73.86, "High"), ("Dahej SEZ", "Gujarat", "Chemicals", 21.7, 72.55, "High"), ("Taloja MIDC", "Maharashtra", "Chemicals", 19.07, 73.12, "High"),
			("Sriperumbudur", "Tamil Nadu", "Manufacturing", 12.97, 79.94, "Medium"), ("Haldia", "West Bengal", "Oil & Gas", 22.06, 88.07, "Medium"), ("Kolhapur Sugar Belt", "Maharashtra", "Sugar", 16.7, 74.24, "High")):
		if not frappe.db.exists("Target Cluster", n):
			frappe.get_doc({"doctype": "Target Cluster", "cluster_name": n, "state": st, "industry": ind, "latitude": la, "longitude": ln, "priority": pr}).insert()
	for per, v, tg in (("2026-12", "Temporary Sheds", 900000), ("2026-12", "Permanent & Industrial Sheds", 2500000), ("2026-12", "Specialty Structures", 600000)):
		if not frappe.db.exists("MIS Target", {"period": per, "vertical": v}):
			frappe.get_doc({"doctype": "MIS Target", "period": per, "company": CO, "vertical": v, "revenue_target": tg, "margin_target_pct": 25, "utilisation_target_pct": 75}).insert()
	for n, d, r, nb, rate, oh in (("Base case", 0, 70, 5000, 10, 600000), ("Slow collections (+30d)", 30, 70, 5000, 10, 600000), ("Weak renewals (40%)", 0, 40, 0, 0, 600000), ("Seasonal peak (monsoon)", 0, 85, 20000, 9, 750000)):
		if not frappe.db.exists("Forecast Scenario", n):
			frappe.get_doc({"doctype": "Forecast Scenario", "scenario_name": n, "collection_delay_days": d, "renewal_rate_pct": r, "new_business_sqft_per_month": nb, "new_business_rate": rate, "monthly_overheads": oh}).insert()


@step
def shed_infrastructure():
	from shivji_valji.finance import shed_after_insert

	for n in frappe.get_all("Shed", pluck="name"):
		d = frappe.get_doc("Shed", n)
		if not d.cost_center:
			shed_after_insert(d)
	from shivji_valji.setup.demo import CO as _c
	# design quantities
	for s in frappe.get_all("Shed", fields=["name", "area_sqft", "product"]):
		d = frappe.get_doc("Shed", s.name)
		if not d.design_items:
			k = s.area_sqft / 1000
			d.append("design_items", {"item": "MAT-BLK-001", "design_qty": round(k * 18), "returnable": 0})
			d.append("design_items", {"item": "MAT-BLK-002", "design_qty": round(k * 22), "returnable": 0})
			d.append("design_items", {"item": "MAT-CON-001", "design_qty": round(k * 1), "returnable": 0})
			d.save(ignore_permissions=True)


@step
def stock_demo():
	ab = AB
	if frappe.db.count("Stock Entry", {"docstatus": 1}):
		return
	def se(typ, items, **kw):
		d = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": typ, "company": CO, "items": items, **kw})
		d.insert(ignore_permissions=True)
		d.submit()
		return d
	rec = [("MAT-BLK-001", 4000, 120), ("MAT-BLK-002", 6000, 95), ("MAT-BLK-003", 2500, 310), ("MAT-SER-001", 120, 18500)]
	se("Material Receipt", [{"item_code": c, "qty": q, "basic_rate": r, "t_warehouse": f"Yard - {ab}"} for c, q, r in rec])
	sheds = frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["name", "warehouse", "area_sqft"], limit=6)
	for s in sheds[:5]:
		k = s.area_sqft / 1000
		se("Material Transfer", [{"item_code": "MAT-BLK-001", "qty": round(k * 18), "s_warehouse": f"Yard - {ab}", "t_warehouse": s.warehouse}, {"item_code": "MAT-BLK-002", "qty": round(k * 22), "s_warehouse": f"Yard - {ab}", "t_warehouse": s.warehouse}], custom_shed=s.name)
	se("Material Transfer", [{"item_code": "MAT-BLK-003", "qty": 300, "s_warehouse": f"Yard - {ab}", "t_warehouse": f"Job Work - Sharma Fabricators - {ab}"}])
	se("Material Transfer", [{"item_code": "MAT-BLK-002", "qty": 120, "s_warehouse": f"Yard - {ab}", "t_warehouse": f"Scrap and Loss - {ab}"}])
	if sheds:
		se("Material Transfer", [{"item_code": "MAT-BLK-001", "qty": 200, "s_warehouse": f"Yard - {ab}", "t_warehouse": f"Goods In Transit - {ab}"}], custom_shed=sheds[-1].name,
			custom_vehicle_no="MH-04-AB-1234", custom_lr_no="LR-88231", custom_transporter="Rajdhani Roadways", custom_eta=frappe.utils.add_to_date(frappe.utils.now_datetime(), days=1))


@step
def workforce_demo():
	co = CO
	rows = [("Ramesh Pawar", "Daily Wage", "Skilled", 900, True), ("Sunil Jadhav", "Daily Wage", "Semi-skilled", 750, True), ("Imran Shaikh", "Daily Wage", "Skilled", 950, True), ("Dinesh Yadav", "Daily Wage", "Unskilled", 600, False),
		("Vijay Kamble", "Output Based", "Skilled", 0, True), ("Anil Gupta", "Monthly", "Supervisor", 0, True), ("Pooja Nair", "Monthly", "Supervisor", 0, True), ("Kiran Desai", "Monthly", "Skilled", 0, False)]
	for i, (n, wt, sk, rate, full) in enumerate(rows):
		if frappe.db.exists("Employee", {"employee_name": n}):
			continue
		f, l = n.split(" ")
		e = frappe.get_doc({"doctype": "Employee", "first_name": f, "last_name": l, "gender": "Male" if i != 6 else "Female", "date_of_birth": "1990-05-1" + str(i % 9 + 1), "date_of_joining": "2025-04-01", "company": co, "status": "Active",
			"custom_worker_type": wt, "custom_skill_level": sk, "custom_daily_rate": rate, "custom_ot_rate": rate / 8 * 1.5 if rate else 0, "holiday_list": "SVS 2026-27", "department": f"Site Crew - {AB}" if wt != "Monthly" else f"Operations - {AB}",
			"custom_id_number": f"XXXX-XXXX-{4000 + i}" if full or i == 3 else "", "bank_name": "HDFC Bank (Demo)" if full else "", "bank_ac_no": f"5020001{i:04d}" if full else "", "custom_uan": f"1012345{i:05d}" if full else "", "custom_esic_no": f"31001{i:05d}" if full else "",
			"custom_medical_expiry": add_months(TODAY, 8 if full else -1), "custom_insurance_expiry": add_months(TODAY, 10 if i != 2 else 0) if full else None, "custom_training_expiry": add_months(TODAY, 6 if full else 1), "cell_number": f"98200{i:05d}"})
		if full:
			e.image = "/assets/shivji_valji/images/shivji-logo.png"
		e.flags.ignore_mandatory = True
		e.insert(ignore_permissions=True)
	frappe.db.set_value("Employee", {"employee_name": "Imran Shaikh"}, "custom_insurance_expiry", add_days(TODAY, 12))
	for e in frappe.get_all("Employee", fields=["name"]):
		frappe.get_doc("Employee", e.name).save(ignore_permissions=True)
	for e in frappe.get_all("Employee", filters={"custom_worker_type": ["!=", ""]}, fields=["name", "custom_worker_type", "custom_skill_level"]):
		if not frappe.db.exists("Employee Skill Map", {"employee": e.name}):
			try:
				sk = "Bamboo Frame Specialist" if e.custom_worker_type == "Daily Wage" else "Working at Height"
				frappe.get_doc({"doctype": "Employee Skill Map", "employee": e.name, "employee_skills": [{"skill": sk, "proficiency": 0.8 if e.custom_skill_level in ("Skilled", "Supervisor") else 0.4}]}).insert(ignore_permissions=True)
			except Exception:
				pass
	for e in frappe.get_all("Employee", filters={"custom_worker_type": "Daily Wage"}, pluck="name"):
		for k in range(1, 6):
			d = add_days(TODAY, -k)
			if d.weekday() != 6 and not frappe.db.exists("Attendance", {"employee": e, "attendance_date": d}):
				try:
					a = frappe.get_doc({"doctype": "Attendance", "employee": e, "attendance_date": d, "status": "Present", "company": CO})
					a.insert(ignore_permissions=True)
					a.submit()
				except Exception:
					pass
	if not frappe.db.exists("Job Opening", {"job_title": "Site Supervisor"}):
		try:
			frappe.get_doc({"doctype": "Job Opening", "job_title": "Site Supervisor", "designation": frappe.db.get_value("Designation", {}, "name") or "Supervisor", "company": CO, "status": "Open", "description": "Supervise shed erection crews"}).insert(ignore_permissions=True)
		except Exception:
			pass


@step
def site_ops_demo():
	if frappe.db.count("Site Daily Report"):
		return
	sheds = frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["name", "plant", "customer", "sales_order", "area_sqft"], limit=5)
	emps = [e.name for e in frappe.get_all("Employee", filters={"custom_file_complete": 1, "custom_worker_type": ["in", ["Daily Wage", "Output Based"]]}, fields=["name"])]
	for i, s in enumerate(sheds):
		r = frappe.get_doc({"doctype": "Site Daily Report", "shed": s.name, "report_date": add_days(TODAY, -1), "progress_basis": "Area (sq ft)", "area_done_today": 500, "cumulative_area": s.area_sqft * 0.8, "stage": "Erection",
			"remarks": "Roof sheeting in progress", "extra_work": 1 if i == 1 else 0, "extra_work_note": "Additional 250 sq ft lean-to at client request" if i == 1 else None,
			"crew": [{"employee": e, "present": 1, "shed": s.name} for e in emps[:3]], "photos": [{"photo": "/assets/shivji_valji/images/shivji-logo.png", "caption": "Progress", "latitude": 19.07, "longitude": 72.87}]})
		r.insert(ignore_permissions=True)
		r.submit()
		frappe.get_doc({"doctype": "Site Diary Entry", "shed": s.name, "activity": "Erected 4 bays; anchoring check pending", "photo": "/assets/shivji_valji/images/shivji-logo.png", "latitude": 19.07, "longitude": 72.87}).insert(ignore_permissions=True)
		frappe.get_doc({"doctype": "Site Visit Log", "shed": s.name, "plant": s.plant, "purpose": "Progress Check", "latitude": 19.07, "longitude": 72.87}).insert(ignore_permissions=True)
	for i, s in enumerate(sheds[:3]):
		d = frappe.get_doc({"doctype": "Site Document", "doc_type": ["Work Completion Certificate", "Handover Certificate", "Balance Material Note"][i], "shed": s.name, "status": "Draft" if i == 2 else "Signed", "client_signatory": "Plant Head", "client_sign": SIG if i < 2 else None})
		d.insert(ignore_permissions=True)
	for stage, s in (("Erection", sheds[0]), ("Anchoring", sheds[1])):
		c = frappe.get_doc({"doctype": "Site Checklist", "shed": s.name, "template": stage})
		c.insert(ignore_permissions=True)
		for j, r in enumerate(c.results):
			r.result = "Not OK" if (stage == "Anchoring" and j == 1) else "OK"
			r.remark = "Guy rope slack on north side" if r.result == "Not OK" else ""
		c.save()
		c.submit()
	# gate pass for a client
	cust, plant = sheds[0].customer, sheds[0].plant
	good = [e for e in emps[:2]]
	try:
		frappe.get_doc({"doctype": "Gate Pass", "customer": cust, "plant": plant, "shed": sheds[0].name, "valid_from": TODAY, "valid_to": add_days(TODAY, 60), "status": "Ready", "workers": [{"employee": e} for e in good]}).insert(ignore_permissions=True)
	except Exception as ex:
		frappe.log_error(str(ex), "gatepass demo")
	# joint measurement
	for s in sheds[:2]:
		jm = frappe.get_doc({"doctype": "Joint Measurement", "shed": s.name, "period_from": add_days(TODAY, -35), "period_to": add_days(TODAY, -6), "measured_area": s.area_sqft * 0.98, "supervisor": "Administrator", "supervisor_sign": SIG, "client_rep": "Plant Head", "client_sign": SIG})
		jm.insert(ignore_permissions=True)
		jm.submit()


@step
def commercial_demo():
	sheds = frappe.get_all("Shed", fields=["name", "customer", "plant", "sales_order", "product", "end_date", "status"], order_by="end_date")
	# early start approval
	so = frappe.db.get_value("Sales Order", {"po_no": "DEMO-PO-011"}, "name") or frappe.db.get_value("Sales Order", {"custom_po_stage": "Returned with Comments"}, "name")
	if so and not frappe.db.exists("Early Start Approval", {"sales_order": so}):
		frappe.get_doc({"doctype": "Early Start Approval", "sales_order": so, "reason": "Client site ready; PO comments pending legal. Email commitment from plant head.", "risk_value": 350000}).insert(ignore_permissions=True)
	# handover packs for submitted SOs
	for n in frappe.get_all("Sales Order", filters={"docstatus": 1, "custom_handover_signed": 1}, pluck="name", limit=3):
		if not frappe.db.exists("Handover Pack", {"sales_order": n}):
			try:
				hp = frappe.get_doc({"doctype": "Handover Pack", "sales_order": n, "site_access": "Gate 3; security pass 24h before; PPE mandatory", "special_commitments": "Erection to complete within 72 hours of mobilisation"})
				hp.insert(ignore_permissions=True)
				hp.submit()
			except Exception as e:
				frappe.log_error(str(e), "handover demo")
	# extensions: one pending extend decision, one dismantle
	live = [s for s in sheds if s.status in ("Live", "Extension")]
	if live and not frappe.db.count("Shed Extension"):
		s = live[0]
		e = frappe.get_doc({"doctype": "Shed Extension", "shed": s.name, "decision": "Extend", "new_end_date": add_months(s.end_date, 3), "agreed_rate": None, "po_status": "Requested"})
		e.insert(ignore_permissions=True)
		e.submit()
	# repairs flagged billable raise billing flags
	for s in live[:3]:
		d = frappe.get_doc("Shed", s.name)
		if not d.repairs:
			d.append("repairs", {"repair_date": add_days(TODAY, -10), "cause": "Storm damage to tarpaulin", "labour_cost": 6000, "material_cost": 14000, "billable": 1})
			d.save(ignore_permissions=True)
	# promise to pay
	for i, si in enumerate(frappe.get_all("Sales Invoice", filters={"docstatus": 1, "outstanding_amount": [">", 0]}, fields=["name", "outstanding_amount"], limit=3)):
		if not frappe.db.exists("Promise to Pay", {"sales_invoice": si.name}):
			frappe.get_doc({"doctype": "Promise to Pay", "sales_invoice": si.name, "promised_date": add_days(TODAY, 5 if i == 0 else -6), "promised_amount": si.outstanding_amount / 2, "promised_by": "Accounts Head", "notes": "Promised on call"}).insert(ignore_permissions=True)
	# auctions
	if not frappe.db.count("Reverse Auction"):
		for i, (cust, plant, item, floor_mult) in enumerate((("Reliance Industries Ltd", "Jamnagar Refinery", "SHD-TMP-001", 1), ("Larsen & Toubro Ltd", "Hazira Works", "SHD-PRM-002", 1), ("Tata Chemicals Ltd", "Mithapur Works", "SHD-PRM-003", 1))):
			rc = frappe.db.get_value("Rental Costing", {"customer": cust, "product": item}, ["name", "target_price_psf_pm", "floor_price_psf_pm"], as_dict=1)
			if not rc:
				continue
			t, fl = rc.target_price_psf_pm, rc.floor_price_psf_pm
			a = frappe.get_doc({"doctype": "Reverse Auction", "customer": cust, "plant": plant_of(cust, plant), "product": item, "rental_costing": rc.name, "auction_date": add_days(TODAY, -30 * (i + 1)), "status": "Completed" if i < 2 else "Planned",
				"rounds": [{"round_no": 1, "our_bid": t, "our_rank": "L3", "l1_price": t * 0.93, "l1_bidder": "Competitor A"}, {"round_no": 2, "our_bid": t * 0.96, "our_rank": "L2", "l1_price": t * 0.91, "l1_bidder": "Competitor A"}, {"round_no": 3, "our_bid": max(fl, t * 0.92), "our_rank": "L1" if i == 0 else "L2", "l1_price": t * 0.915, "l1_bidder": "Us" if i == 0 else "Competitor B"}] if i < 2 else []})
			if i < 2:
				a.final_l1_price, a.winner, a.result = t * 0.915, "Shivji Valji" if i == 0 else "Competitor B", "Won" if i == 0 else "Lost"
				a.post_mortem = "Matched L1 in final round" if i == 0 else "Competitor undercut below our floor; walk away was correct."
			a.insert(ignore_permissions=True)
	# account plans
	for c in ("JSW Steel Ltd", "Reliance Industries Ltd"):
		if not frappe.db.exists("Account Plan", {"customer": c}):
			frappe.get_doc({"doctype": "Account Plan", "customer": c, "plan_year": "2026-27", "relationship_owner": "Administrator", "objectives": "Grow share of plant-shutdown sheds; convert supply-only to rental.",
				"whitespace": [{"product": "SHD-PRM-001", "buys_today": 0, "potential_sqft": 25000, "note": "PEB for new bay"}, {"product": "SHD-TMP-001", "buys_today": 1, "potential_sqft": 12000}], "risks": "Receivable ageing > 60 days on one plant."}).insert(ignore_permissions=True)


def plant_of(c, p):
	return frappe.db.get_value("Client Plant", {"customer": c, "plant_name": p}, "name")


@step
def ops_demo():
	if not frappe.db.count("Transport Trip"):
		for i, (fr, to, vt, qs) in enumerate((("Mumbai Yard", "Jamnagar", "32 ft MXL", [("Rajdhani Roadways", 78000), ("Konkan Transport Co", 82000), ("Patel Carriers", 75500)]), ("Mumbai Yard", "Dolvi", "20 ft Truck", [("Konkan Transport Co", 18500), ("Rajdhani Roadways", 21000)]),
				("Mumbai Yard", "Jamnagar", "32 ft MXL", [("Rajdhani Roadways", 81000), ("Patel Carriers", 79000)]))):
			frappe.get_doc({"doctype": "Transport Trip", "from_location": fr, "to_location": to, "vehicle_type": vt, "trip_date": add_days(TODAY, -20 * (i + 1)), "quotes": [{"transporter": t, "rate": r, "selected": 1 if r == min(x[1] for x in qs) else 0} for t, r in qs], "status": "Delivered"}).insert(ignore_permissions=True)
	if not frappe.db.count("Warehouse Work Log"):
		emps = frappe.get_all("Employee", filters={"custom_worker_type": "Daily Wage"}, pluck="name")
		for i, (act, item, qty) in enumerate((("Sorting", "MAT-BLK-001", 800), ("Repair", "MAT-BLK-002", 300), ("Refurbishment", "MAT-SER-001", 20), ("Loading", "MAT-BLK-003", 600))):
			frappe.get_doc({"doctype": "Warehouse Work Log", "activity": act, "worker": emps[i % len(emps)] if emps else None, "item": item, "qty": qty, "returned_on": add_days(TODAY, -9), "ready_for_dispatch_on": add_days(TODAY, -9 + 2 + i)}).insert(ignore_permissions=True)
	if not frappe.db.count("Material Upkeep Entry"):
		sh = frappe.get_all("Shed", pluck="name", limit=3)
		for i, (it, ty, c) in enumerate((("MAT-BLK-002", "Refurbishment", 18000), ("MAT-BLK-002", "Cleaning", 6000), ("MAT-SER-001", "Repair", 42000), ("MAT-BLK-001", "Handling", 9000), ("MAT-BLK-003", "Storage", 12000))):
			frappe.get_doc({"doctype": "Material Upkeep Entry", "item": it, "shed": sh[i % len(sh)], "cycle_no": 1 + i % 2, "upkeep_type": ty, "cost": c, "qty": 100}).insert(ignore_permissions=True)
	if not frappe.db.count("Client Compliance Requirement"):
		for cust in ("JSW Steel Ltd", "Reliance Industries Ltd", "Tata Chemicals Ltd"):
			for dt_, day, port in (("Wage Register", 7, "Client vendor portal"), ("PF Challan", 15, "Client vendor portal"), ("Insurance Policy", 25, "Email to safety dept")):
				frappe.get_doc({"doctype": "Client Compliance Requirement", "customer": cust, "document_type": dt_, "format": "Client template (PDF)", "portal": port, "due_day": day, "owner_user": "Administrator", "checker_user": "sales.owner1@shivji-poc.local"}).insert(ignore_permissions=True)
	from shivji_valji.ops import generate_compliance_calendar, generate_pm_tasks
	generate_compliance_calendar()
	generate_pm_tasks()
	c = frappe.db.get_value("Compliance Calendar Item", {}, "name")
	if c and not frappe.db.count("Compliance Rejection"):
		d = frappe.get_doc("Compliance Calendar Item", c)
		d.append("rejections", {"rejected_on": add_days(TODAY, -12), "reason": "PF challan month mismatch", "action_taken": "Re-generated pack and resubmitted", "resubmitted_on": add_days(TODAY, -10)})
		d.save(ignore_permissions=True)
	from shivji_valji.finance import create_month_close
	create_month_close(add_months(TODAY, -1))
	# purchase bill + payment run
	if not frappe.db.count("Purchase Invoice"):
		pi = frappe.get_doc({"doctype": "Purchase Invoice", "supplier": "Bamboo & Timber Traders", "company": CO, "bill_no": "BT-2231", "bill_date": add_days(TODAY, -10), "posting_date": add_days(TODAY, -10), "due_date": add_days(TODAY, 20),
			"items": [{"item_code": "MAT-CON-001", "qty": 100, "rate": 300}]})
		pi.insert(ignore_permissions=True)
		pi.submit()
		ba = frappe.db.get_value("Bank Account", {"is_company_account": 1}, "name")
		if ba:
			pr = frappe.get_doc({"doctype": "Payment Run", "bank_account": ba, "lines": [{"purchase_invoice": pi.name, "mode": "NEFT"}]})
			pr.insert(ignore_permissions=True)


@step
def calls_ai_briefs():
	from shivji_valji import jobs
	from shivji_valji.ai import make_draft
	for c in ("JSW Steel Ltd", "Reliance Industries Ltd"):
		if frappe.db.exists("DocType", "Call Log") and not frappe.db.exists("Call Log", {"reference_docname": c}):
			try:
				frappe.get_doc({"doctype": "Call Log", "id": f"demo-{c[:4]}", "from": "+919876500001", "to": "+912266000000", "type": "Outgoing", "status": "Completed", "duration": 184, "reference_doctype": "Customer", "reference_docname": c,
					"links": [{"link_doctype": "Customer", "link_name": c}]}).insert(ignore_permissions=True)
			except Exception as e:
				print("call log:", str(e)[:120])
	si = frappe.db.get_value("Sales Invoice", {"docstatus": 1, "outstanding_amount": [">", 0]}, "name")
	if si and not frappe.db.count("AI Draft"):
		make_draft("Collection Reminder", "Sales Invoice", si)
	if not frappe.db.count("AI Extraction"):
		q = frappe.db.get_value("Quotation", {"docstatus": 1}, "name")
		frappe.get_doc({"doctype": "AI Extraction", "doc_kind": "Customer PO", "compare_to": q, "source_text": "PO No 4500123 dated 01-12-2026. Monsoon tarpaulin shed 8000 sq ft x 4 months @ Rs 7.60. Payment 45 days. Penalty 0.5%/week for delay.", "status": "Draft"}).insert(ignore_permissions=True)
	if not frappe.db.count("Business Brief"):
		jobs.make_daily_briefs()
		jobs.weekly()
	from shivji_valji import sales
	sales.auto_opportunities()
	sales.refresh_account_health()
	sales.touch_cadence_job()
	sales.contract_end_alerts()
	sales.po_consumption_alerts()


@step
def prints_notifications_views():
	def pf(name, dt, html):
		if frappe.db.exists("Print Format", name):
			frappe.delete_doc("Print Format", name, force=1)
		frappe.get_doc({"doctype": "Print Format", "name": name, "doc_type": dt, "module": "Shivji Valji", "custom_format": 1, "disabled": 0, "print_format_type": "Jinja", "html": html, "standard": "No"}).insert(ignore_permissions=True)
	head = '<div style="display:flex;justify-content:space-between;border-bottom:2px solid #1f4e79;padding-bottom:8px"><img src="/assets/shivji_valji/images/shivji-logo.png" style="height:56px"><div style="text-align:right;font-size:11px">Shivji Valji Sheds Pvt. Ltd.<br>31st Floor, Marathon Futurex, N M Joshi Marg, Mumbai 400013<br>info@shivjivalji.com</div></div>'
	pf("Shed Quotation", "Quotation", head + '''<h3>Quotation {{ doc.name }} (v{{ doc.custom_version or 1 }})</h3><p>To: <b>{{ doc.party_name }}</b>{% if doc.custom_plant %} &middot; Plant: {{ doc.custom_plant }}{% endif %}<br>Date: {{ doc.get_formatted("transaction_date") }} &middot; Valid till: {{ doc.get_formatted("valid_till") }}</p>
<table class="table table-bordered"><tr><th>Shed type</th><th>Description</th><th class="text-right">Area x months</th><th class="text-right">Rate / sq ft / month</th><th class="text-right">Amount</th></tr>{% for i in doc.items %}<tr><td>{{ i.item_name }}</td><td>{{ i.description }}</td><td class="text-right">{{ i.qty }}</td><td class="text-right">{{ i.get_formatted("rate") }}</td><td class="text-right">{{ i.get_formatted("amount") }}</td></tr>{% endfor %}</table>
<p><b>Total: {{ doc.get_formatted("grand_total") }}</b></p>{% if doc.terms %}<h5>Terms & Conditions</h5>{{ doc.terms }}{% endif %}''')
	pf("Proforma Invoice", "Sales Order", head + '''<h3>PROFORMA INVOICE - Advance</h3><p>Against Sales Order <b>{{ doc.name }}</b> / PO {{ doc.po_no }}<br>Client: {{ doc.customer_name }} &middot; Plant: {{ doc.custom_plant }}</p>
<table class="table table-bordered"><tr><th>Milestone</th><th>%</th><th class="text-right">Amount</th><th>Due</th></tr>{% for m in doc.custom_billing_schedule %}{% if m.milestone == "Advance" %}<tr><td>{{ m.milestone }}</td><td>{{ m.percent }}</td><td class="text-right">{{ frappe.utils.fmt_money(m.amount) }}</td><td>{{ m.due_date }}</td></tr>{% endif %}{% endfor %}</table><p>This is not a tax invoice. Please remit the advance to release mobilisation.</p>''')
	pf("Handover Pack Sheet", "Handover Pack", head + '''<h3>Sales-to-Operations Handover - {{ doc.name }}</h3><p>{{ doc.customer }} / {{ doc.plant }} &middot; {{ doc.sales_order }}<br>Area: {{ doc.area_sqft }} sq ft &middot; {{ doc.start_date }} to {{ doc.end_date }}</p><h5>Scope</h5>{{ doc.scope }}<h5>Payment milestones</h5>{{ doc.payment_milestones }}
<h5>Contacts</h5><pre>{{ doc.contacts }}</pre><h5>Site access & gate rules</h5><p>{{ doc.site_access }}</p><h5>Compliance needs</h5><p>{{ doc.compliance_needs }}</p><h5>Special commitments</h5><p>{{ doc.special_commitments }}</p><p>Operations sign-off: {{ doc.ops_signoff_by }} on {{ doc.ops_signoff_on }}</p>''')
	pf("Gate Pass Pack", "Gate Pass", head + '''<h3>Gate Pass Pack {{ doc.name }}</h3><p>{{ doc.customer }} / {{ doc.plant }}<br>Valid {{ doc.valid_from }} to {{ doc.valid_to }}</p><table class="table table-bordered"><tr><th>#</th><th>Worker</th><th>ID</th><th>File</th></tr>{% for w in doc.workers %}<tr><td>{{ loop.index }}</td><td>{{ w.employee_name }}</td><td>{{ w.id_number }}</td><td>{{ w.file_status }}</td></tr>{% endfor %}</table><p>Required documents: {{ doc.required_docs }}</p>''')
	pf("Site Certificate", "Site Document", head + '''{{ doc.content }}<br><br><p>Client signatory: {{ doc.client_signatory }}</p>{% if doc.client_sign %}<img src="{{ doc.client_sign }}" style="height:60px">{% endif %}<p>Date: {{ doc.signed_on or "" }}</p>''')
	def notif(name, dt, event, cond, subject, msg, roles):
		if frappe.db.exists("Notification", name):
			return
		frappe.get_doc({"doctype": "Notification", "name": name, "subject": subject, "document_type": dt, "event": event, "condition": cond, "channel": "System Notification", "message": msg, "enabled": 1,
			"recipients": [{"receiver_by_role": r} for r in roles]}).insert(ignore_permissions=True)
	notif("PO Returned with Comments", "Sales Order", "Save", 'doc.custom_po_stage == "Returned with Comments"', "PO {{ doc.name }} returned with comments", "PO {{ doc.name }} for {{ doc.customer }} was returned with comments. Review and revert.", ["Sales Manager"])
	notif("Critical Site Issue", "Site Issue", "New", 'doc.severity == "Critical"', "Critical site issue {{ doc.name }}", "{{ doc.title }} at {{ doc.shed }}. Target {{ doc.target_date }}", ["Operations Manager", "Director"])
	notif("Billing Flag Raised", "Billing Flag", "New", None, "Billing flag {{ doc.name }}: {{ doc.flag_type }}", "{{ doc.flag_type }} for {{ doc.sales_order }} (~{{ doc.estimated_amount }}) must be billed.", ["Billing Executive", "Accounts Manager"])
	if not frappe.db.exists("Calendar View", "Compliance Calendar Item"):
		frappe.get_doc({"doctype": "Calendar View", "name": "Compliance Calendar Item", "reference_doctype": "Compliance Calendar Item", "subject_field": "requirement", "start_date_field": "due_date", "end_date_field": "due_date"}).insert(ignore_permissions=True)
	frappe.db.set_single_value("System Settings", "enable_scheduler", 1) if False else None


def run():
	for fn in (geo_and_clusters, shed_infrastructure, stock_demo, workforce_demo, site_ops_demo, commercial_demo, ops_demo, calls_ai_briefs, prints_notifications_views):
		fn()
	print("\n".join(f"{n}: {r}" for n, r in RESULTS))
