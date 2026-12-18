import frappe
from frappe.utils import add_days, add_months, getdate

from shivji_valji.setup.demo import OWNERS
from shivji_valji.setup.seed1 import FIRST, LAST
from shivji_valji.setup.seed_common import *

SRC = ["Website", "WhatsApp", "Referral", "Tender Portal", "Phone", "Email"]
TIERS = ["Tier 1 - Site visit in 2 days", "Tier 2 - Site visit in 7 days", "Tier 3 - Remote qualification"]
PRODS = ["SHD-TMP-001", "SHD-TMP-002", "SHD-TMP-003", "SHD-TMP-004", "SHD-PRM-001", "SHD-PRM-002", "SHD-PRM-004", "SHD-SPL-001", "SHD-SPL-002", "SHD-PRM-005"]
INDS = ["Cement", "Sugar", "Steel", "Agriculture", "Construction", "Infrastructure", "Manufacturing", "Chemicals", "Warehousing & Logistics", "Oil & Gas"]
CITIES = [("Pune", "Maharashtra"), ("Nashik", "Maharashtra"), ("Surat", "Gujarat"), ("Vadodara", "Gujarat"), ("Indore", "Madhya Pradesh"), ("Jaipur", "Rajasthan"), ("Chennai", "Tamil Nadu"), ("Hyderabad", "Telangana"), ("Nagpur", "Maharashtra"), ("Kolkata", "West Bengal")]
STATUS = ["Lead", "Open", "Replied", "Opportunity", "Quotation", "Interested", "Do Not Contact"]
LANG = ["English", "Hindi", "Marathi", "Gujarati"]


@safe("leads")
def leads():
	n = 0
	for i in range(34):
		city, st = CITIES[i % len(CITIES)]
		co = f"{city} {R.choice(['Agro', 'Steel', 'Infra', 'Logistics', 'Polymers', 'Foods', 'Textiles', 'Projects'])} {R.choice(['Pvt Ltd', 'Ltd', 'Industries'])} #{i + 1}"
		if frappe.db.exists("Lead", {"company_name": co}):
			continue
		area = R.choice([2000, 4500, 6000, 9000, 12000, 18000, 25000])
		l = frappe.get_doc({"doctype": "Lead", "first_name": R.choice(FIRST), "last_name": R.choice(LAST), "company_name": co, "city": city, "state": st, "country": "India", "industry": INDS[i % len(INDS)],
			"utm_source": SRC[i % len(SRC)], "custom_product": R.choice(PRODS), "custom_area_sqft": area, "custom_est_value": area * R.randint(150, 450), "custom_language": R.choice(LANG), "custom_tier": TIERS[i % 3],
			"custom_wording": f"Need shed of {area} sq ft in {city} for {R.randint(2, 10)} months.", "email_id": f"seed{i}@demo-lead.example", "status": STATUS[i % len(STATUS)], "lead_owner": OWNERS[i % 3]})
		l.insert()
		backdate("Lead", l.name, f"{add_days(TODAY, -R.randint(3, 200))} 10:00:00")
		n += 1
	return n


@safe("costings + quotations")
def quotes():
	custs = [c for c in frappe.get_all("Customer", filters={"customer_group": "Legal Entity"}, pluck="name")]
	n = {"won": 0, "lost": 0, "open": 0}
	for i in range(30):
		cust = custs[i % len(custs)]
		plants = frappe.get_all("Client Plant", filters={"customer": cust}, pluck="name")
		if not plants:
			continue
		item = PRODS[i % len(PRODS)]
		area = R.choice([3000, 5000, 8000, 10000, 15000, 20000]); mths = R.choice([3, 4, 6, 8, 12])
		try:
			rc = frappe.get_doc({"doctype": "Rental Costing", "customer": cust, "plant": plants[0], "product": item, "area_sqft": area, "period_months": mths, "purchase_cost_psf": R.randint(35, 170),
				"mob_demob": area * 1.5, "labour": area * 3.2, "transport": area * 2.1, "consumables": area * 0.6, "site_overhead_monthly": 15000 + area * 0.4})
			rc.insert()
			rc.quoted_rate_psf_pm = round(rc.target_price_psf_pm * R.choice([1.0, 1.04, 1.1]) + 0.01, 2)
			rc.save()
			d = add_days(TODAY, -R.randint(5, 210))
			q = frappe.get_doc({"doctype": "Quotation", "quotation_to": "Customer", "party_name": cust, "company": CO, "transaction_date": d, "valid_till": add_days(d, 30), "custom_plant": plants[0], "custom_rental_costing": rc.name,
				"order_type": "Sales", "items": [{"item_code": item, "qty": area * mths, "rate": rc.quoted_rate_psf_pm, "uom": "Sq Ft-Month"}]})
			q.insert()
			q.submit()
			rc.db_set("quotation", q.name)
			backdate("Quotation", q.name, f"{d} 11:00:00")
			frappe.db.set_value("Quotation", q.name, "workflow_state", "Approved")
			k = i % 5
			if k in (0, 1):
				frappe.db.set_value("Quotation", q.name, "status", "Ordered"); n["won"] += 1
			elif k in (2, 3):
				try:
					q.reload()
					q.declare_enquiry_lost([{"lost_reason": R.choice(["Price too high", "Lost to competitor (L1)", "Project cancelled / deferred", "No response from client", "Specification not met"])}], [], "Seeded")
					n["lost"] += 1
				except Exception as e:
					frappe.db.set_value("Quotation", q.name, "status", "Lost"); n["lost"] += 1
			else:
				n["open"] += 1
			frappe.db.commit()
		except Exception as e:
			frappe.db.rollback()
			print("  quote skip:", str(e)[:100])
	return n


STAGES = ["Mutually Approved"] * 8 + ["Final PO", "Amended", "Draft PO", "Returned with Comments"]


@safe("sales orders + sheds")
def orders():
	rows = []
	custs = [c for c in frappe.get_all("Customer", filters={"customer_group": "Legal Entity", "name": ["in", [x[0] for x in __import__("shivji_valji.setup.seed1", fromlist=["x"]).NEW_CUSTOMERS]]}, pluck="name")]
	i = 0; made = 0
	for cust in custs:
		for p in frappe.get_all("Client Plant", filters={"customer": cust}, pluck="name"):
			item = PRODS[i % len(PRODS)]
			area = R.choice([4000, 6000, 9000, 12000, 16000, 22000]); mths = R.choice([4, 6, 8, 10, 12])
			off = -R.randint(15, 225)
			rate = frappe.db.get_value("Item Price", {"item_code": item, "selling": 1}, "price_list_rate") or R.choice([7, 9, 11, 14])
			rate = round(float(rate) * R.choice([0.9, 1, 1.1, 1.2]), 2)
			stage = STAGES[i % len(STAGES)]
			i += 1
			po = f"SEED-PO-{i:03d}"
			if frappe.db.exists("Sales Order", {"po_no": po}):
				continue
			try:
				start = add_days(TODAY, off); end = add_months(start, mths)
				dd = end if end > TODAY else add_days(TODAY, 1)
				so = frappe.get_doc({"doctype": "Sales Order", "customer": cust, "company": CO, "transaction_date": add_days(start, -7), "delivery_date": dd, "po_no": po, "po_date": add_days(start, -9), "custom_plant": p,
					"custom_po_stage": stage, "custom_contract_start": start, "custom_contract_end": end, "custom_pending_with": "Client Procurement" if stage in ("Draft PO", "Returned with Comments") else "",
					"custom_handover_signed": 0 if stage in ("Draft PO", "Returned with Comments") else 1,
					"items": [{"item_code": item, "qty": area * mths, "rate": rate, "uom": "Sq Ft-Month", "delivery_date": dd}],
					"custom_billing_schedule": [{"milestone": "Advance", "trigger_type": "Date", "due_date": add_days(start, -3), "percent": 20, "amount": area * mths * rate * 0.2, "invoiced": 1},
						{"milestone": "Monthly Instalment", "trigger_type": "Date", "due_date": add_months(start, 1), "percent": 70, "amount": area * mths * rate * 0.7},
						{"milestone": "Completion", "trigger_type": "Event", "percent": 10, "amount": area * mths * rate * 0.1}]})
				so.flags.ignore_mandatory = True
				so.insert()
				if stage in ("Draft PO", "Returned with Comments"):
					backdate("Sales Order", so.name, f"{add_days(start, -7)} 09:00:00"); frappe.db.commit(); continue
				so.submit()
				backdate("Sales Order", so.name, f"{add_days(start, -7)} 09:00:00")
				status = "Closed" if end < add_days(TODAY, -10) else ("Live" if end >= TODAY else "Extension")
				sh = frappe.get_doc({"doctype": "Shed", "shed_name": f"{p.split('-')[0][:14]} {frappe.db.get_value('Item', item, 'item_name')}", "status": "Live" if status == "Closed" else status, "product": item, "customer": cust, "plant": p,
					"sales_order": so.name, "owner_user": OWNERS[i % 3], "area_sqft": area, "start_date": start, "end_date": end if end >= TODAY else add_days(TODAY, 10 + i), "monthly_rate_psf": rate,
					"condition": ["Good", "Fair", "Needs Repair"][i % 3], "decision": "Pending" if 0 <= (end - TODAY).days <= 60 else "", "cost_to_date": area * rate * 0.5 * max((TODAY - start).days / 30, 0.5)})
				sh.insert()
				if status == "Closed":
					frappe.db.set_value("Shed", sh.name, {"status": "Closed", "end_date": end})
				frappe.db.commit(); made += 1
			except Exception as e:
				frappe.db.rollback(); print("  SO skip:", cust[:20], str(e)[:140])
	return made


@safe("monthly rent invoices + receipts")
def invoices():
	from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
	from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice
	reasons = ["Portal Upload Pending", "Documents Missing", "Dispute", "PO Pending"]
	ni = npay = 0
	for sh in frappe.get_all("Shed", filters={"sales_order": ["like", "%"], "status": ["in", ["Live", "Extension", "Closed"]]}, fields=["name", "sales_order", "plant", "customer", "area_sqft", "start_date", "end_date", "monthly_rate_psf"], order_by="creation"):
		if not sh.sales_order or frappe.db.get_value("Sales Order", sh.sales_order, "docstatus") != 1:
			continue
		start = getdate(sh.start_date); k = 0
		exist = frappe.db.count("Sales Invoice", {"custom_shed": sh.name, "custom_charge_type": "Rent", "docstatus": 1})
		if False:
			continue
		while True:
			bf = add_months(start, k); bt = add_days(add_months(start, k + 1), -1)
			if bf > TODAY or k >= 10 or bf > getdate(sh.end_date):
				break
			k += 1
			if frappe.db.exists("Sales Invoice", {"custom_shed": sh.name, "custom_charge_type": "Rent", "custom_bill_from": bf, "docstatus": ["<", 2]}):
				continue
			try:
				si = make_sales_invoice(sh.sales_order)
				si.custom_plant = sh.plant; si.custom_shed = sh.name; si.custom_charge_type = "Rent"; si.custom_bill_from = bf; si.custom_bill_to = bt
				si.set_posting_time = 1; si.posting_date = bf; si.due_date = add_days(si.posting_date, 30)
				for it in si.items:
					it.qty = sh.area_sqft or 1
					it.enable_deferred_revenue = 0; it.service_start_date = it.service_end_date = None
				age = (TODAY - getdate(si.posting_date)).days
				if age < 45 and R.random() < 0.6:
					si.custom_stuck_reason = R.choice(reasons)
				si.custom_portal_status = R.choice(["Submitted", "Accepted", "Not Submitted"]) if age < 60 else "Accepted"
				si.flags.ignore_mandatory = True
				si.insert(); si.submit(); ni += 1
				if age > 28 and R.random() < 0.75:
					pe = get_payment_entry("Sales Invoice", si.name)
					pe.custom_plant = sh.plant; pe.custom_shed = sh.name
					pe.posting_date = add_days(si.posting_date, R.randint(18, 55)); pe.reference_no = f"UTR{R.randint(10**9, 10**10 - 1)}"; pe.reference_date = pe.posting_date
					if pe.posting_date > TODAY:
						pe.posting_date = pe.reference_date = TODAY
					if R.random() < 0.2:
						pe.references[0].allocated_amount = round(pe.references[0].allocated_amount * 0.6, 2); pe.paid_amount = pe.received_amount = pe.references[0].allocated_amount
					pe.insert(); pe.submit(); npay += 1
					frappe.db.set_value("Payment Entry", pe.name, "workflow_state", "Approved")
				frappe.db.commit()
			except Exception as e:
				frappe.db.rollback(); print("  inv skip:", sh.name, str(e)[:120])
	return f"invoices+{ni} payments+{npay}"


def run():
	leads(); invoices()
