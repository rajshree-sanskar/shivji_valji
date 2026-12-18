import frappe
from frappe.utils import add_days, add_months

from shivji_valji.setup.demo import gstin
from shivji_valji.setup.seed_common import *

NEW_CUSTOMERS = [  # (name, group, industry, tier, state code, pan stub)
	("Konkan Cement Works Ltd", None, "Cement", "A - Key Account", "27", "AAACK1101A"), ("Deccan Sugar Mills Ltd", None, "Sugar", "B - Growth", "27", "AAACD1102B"), ("Western Ports Terminal Pvt Ltd", "Western Ports Group", "Ports & Shipping", "A - Key Account", "24", "AAACW1103C"),
	("Sahyadri Steel Forgings Ltd", None, "Steel", "B - Growth", "27", "AAACS1104D"), ("Gujarat Agro Exports Pvt Ltd", None, "Agriculture", "C - Transactional", "24", "AAACG1105E"), ("Bharat Glass Containers Ltd", None, "Glass", "B - Growth", "09", "AAACB1106F"),
	("Aarav Infra Projects Pvt Ltd", "Aarav Group", "Infrastructure", "A - Key Account", "27", "AAACA1107G"), ("Aarav Metro Constructions Ltd", "Aarav Group", "Construction", "B - Growth", "29", "AAACA1108H"), ("Maharashtra Logistics Park Ltd", None, "Warehousing & Logistics", "B - Growth", "27", "AAACM1109J"),
	("Coastal Beverages Pvt Ltd", None, "Beverages", "C - Transactional", "32", "AAACC1110K"), ("Narmada Chemicals Ltd", None, "Chemicals", "B - Growth", "24", "AAACN1111L"), ("Malwa Oil Refiners Ltd", None, "Oil & Gas", "A - Key Account", "23", "AAACM1112M"),
	("Triveni Manufacturing Co Ltd", None, "Manufacturing", "C - Transactional", "07", "AAACT1113N"), ("Eastern Power Equipment Ltd", None, "Manufacturing", "B - Growth", "19", "AAACE1114P")]
NEW_PLANTS = {"Konkan Cement Works Ltd": [("Raigad Kiln Unit", "Raigad", "Maharashtra", 90), ("Ratnagiri Grinding Unit", "Ratnagiri", "Maharashtra", 330)], "Deccan Sugar Mills Ltd": [("Sangli Mill", "Sangli", "Maharashtra", 380)],
	"Western Ports Terminal Pvt Ltd": [("Kandla Yard", "Kandla", "Gujarat", 860), ("Pipavav Terminal", "Pipavav", "Gujarat", 700)], "Sahyadri Steel Forgings Ltd": [("Satara Works", "Satara", "Maharashtra", 280)],
	"Gujarat Agro Exports Pvt Ltd": [("Rajkot Godown", "Rajkot", "Gujarat", 790)], "Bharat Glass Containers Ltd": [("Firozabad Unit", "Firozabad", "Uttar Pradesh", 1400)],
	"Aarav Infra Projects Pvt Ltd": [("Samruddhi Corridor Camp", "Nagpur", "Maharashtra", 840), ("Mumbai Metro Casting Yard", "Mumbai", "Maharashtra", 12)], "Aarav Metro Constructions Ltd": [("Bengaluru Metro Depot", "Bengaluru", "Karnataka", 980)],
	"Maharashtra Logistics Park Ltd": [("Bhiwandi Park", "Bhiwandi", "Maharashtra", 45), ("Chakan Park", "Chakan", "Maharashtra", 165)], "Coastal Beverages Pvt Ltd": [("Kochi Bottling Plant", "Kochi", "Kerala", 1330)],
	"Narmada Chemicals Ltd": [("Bharuch Complex", "Bharuch", "Gujarat", 380)], "Malwa Oil Refiners Ltd": [("Indore Refinery", "Indore", "Madhya Pradesh", 770)], "Triveni Manufacturing Co Ltd": [("Gurugram Plant", "Gurugram", "Haryana", 1400)],
	"Eastern Power Equipment Ltd": [("Kolkata Works", "Kolkata", "West Bengal", 1960)]}
GEO = {"Raigad": (18.5158, 73.1822), "Ratnagiri": (16.99, 73.30), "Sangli": (16.8524, 74.5815), "Kandla": (23.0333, 70.2167), "Pipavav": (20.9, 71.5), "Satara": (17.6805, 74.0183), "Rajkot": (22.3039, 70.8022),
	"Firozabad": (27.1591, 78.3957), "Nagpur": (21.1458, 79.0882), "Bengaluru": (12.9716, 77.5946), "Bhiwandi": (19.3, 73.06), "Chakan": (18.76, 73.86), "Kochi": (9.9312, 76.2673), "Bharuch": (21.7051, 72.9959),
	"Indore": (22.7196, 75.8577), "Gurugram": (28.4595, 77.0266), "Kolkata": (22.5726, 88.3639), "Mumbai": (19.076, 72.8777)}
STATE_CODE = {"Maharashtra": "27", "Gujarat": "24", "Uttar Pradesh": "09", "Karnataka": "29", "Kerala": "32", "Madhya Pradesh": "23", "Haryana": "06", "West Bengal": "19"}
FIRST = ["Rahul", "Amit", "Suresh", "Mahesh", "Deepak", "Nitin", "Sachin", "Prakash", "Rajesh", "Vikas", "Sanjay", "Manoj", "Ashok", "Santosh", "Ganesh", "Yogesh", "Rohit", "Pradeep", "Kishor", "Tushar"]
LAST = ["Patil", "More", "Shinde", "Chavan", "Jadhav", "Pawar", "Sawant", "Gaikwad", "Kale", "Bhosale", "Yadav", "Singh", "Khan", "Ansari", "Sharma"]


@safe("lost reasons & service items & settings")
def prep():
	for r in ("Price too high", "Lost to competitor (L1)", "Project cancelled / deferred", "No response from client", "Client built / bought own shed", "Specification not met"):
		if not frappe.db.exists("Quotation Lost Reason", r):
			frappe.get_doc({"doctype": "Quotation Lost Reason", "order_lost_reason": r}).insert()
	for c, n in (("Competitor A", 1), ("Competitor B", 1), ("Local contractor", 1)):
		if frappe.db.exists("DocType", "Competitor") and not frappe.db.exists("Competitor", c):
			frappe.get_doc({"doctype": "Competitor", "competitor_name": c}).insert()
	for code, name, hsn, acc in (("SVC-LAB-001", "Contract Labour - Site Erection", "998519", "Site Labour Cost"), ("SVC-TRN-001", "Freight - Material Transport", "996511", "Freight and Forwarding Charges"),
			("SVC-EQP-001", "Equipment Hire - Crane / Lifting Gear", "997319", "Equipment Hire")):
		if not frappe.db.exists("Item", code):
			frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": name, "item_group": "Consumables", "stock_uom": "Nos", "is_stock_item": 0, "gst_hsn_code": hsn, "custom_tracking": "Consumable",
				"item_defaults": [{"company": CO, "expense_account": f"{acc} - {AB}"}]}).insert()
	frappe.db.set_single_value("Shivji Valji Settings", "po_required_above", 250000)
	frappe.db.set_single_value("Shivji Valji Settings", "maker_checker", 1)
	workflows(False)


@safe("customers/plants/contacts")
def customers():
	for name, grp, ind, tier, sc, pan in NEW_CUSTOMERS:
		if grp and not frappe.db.exists("Customer", grp):
			frappe.get_doc({"doctype": "Customer", "customer_name": grp, "customer_type": "Company", "customer_group": "Group Client", "territory": "India", "industry": ind, "custom_account_tier": tier}).insert()
		if not frappe.db.exists("Customer", name):
			c = frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": "Company", "customer_group": "Legal Entity", "territory": "India", "industry": ind, "custom_account_tier": tier, "custom_group_client": grp,
				"custom_approved_by": "Administrator", "custom_health": "Green", "gstin": gstin(sc, pan), "gst_category": "Registered Business", "custom_last_contact": add_days(TODAY, -R.randint(2, 60)),
				"custom_interest_rate": 18 if tier.startswith("A") else 0, "custom_contract_ref": 1 if tier.startswith("A") else 0, "account_manager": R.choice(["Administrator", "sales.owner1@shivji-poc.local", "sales.owner2@shivji-poc.local"])})
			c.flags.ignore_mandatory = True
			c.insert()
	# also give existing customers an interest/account manager so reports vary
	for i, c in enumerate(frappe.get_all("Customer", filters={"customer_group": "Legal Entity"}, pluck="name")):
		frappe.db.set_value("Customer", c, {"account_manager": ["Administrator", "sales.owner1@shivji-poc.local", "sales.owner2@shivji-poc.local"][i % 3], "custom_supply_only": 1 if i % 11 == 5 else 0})
	i = 0
	for cust, plants in NEW_PLANTS.items():
		for pn, city, st, km in plants:
			if frappe.db.exists("Client Plant", {"customer": cust, "plant_name": pn}):
				continue
			g = GEO.get(city, (20.0, 77.0))
			ind = frappe.db.get_value("Customer", cust, "industry")
			cg = frappe.db.get_value("Customer", cust, "gstin")
			frappe.get_doc({"doctype": "Client Plant", "customer": cust, "plant_name": pn, "city": city, "state": st, "industry": ind, "distance_from_yard_km": km, "latitude": g[0], "longitude": g[1],
				"gstin": gstin(STATE_CODE.get(st, "27"), cg[2:12]), "account_tier": frappe.db.get_value("Customer", cust, "custom_account_tier"), "relationship_owner": ["Administrator", "sales.owner1@shivji-poc.local", "sales.owner2@shivji-poc.local"][i % 3],
				"plant_head": f"{R.choice(FIRST)} {R.choice(LAST)}", "procurement_contact": f"Procurement - {pn}", "accounts_contact": f"Accounts - {pn}", "last_contact_date": add_days(TODAY, -R.randint(1, 45)), "address": f"{pn}, {city}, {st}"}).insert()
			i += 1
	roles = ["Decision Maker", "Procurement", "Plant Head", "Accounts"]
	n = 0
	for p in frappe.get_all("Client Plant", fields=["name", "customer", "plant_name", "plant_head"]):
		for k in range(2):
			fn = R.choice(FIRST); ln = R.choice(LAST)
			if frappe.db.exists("Contact", {"first_name": fn, "last_name": ln, "company_name": p.customer}):
				continue
			n += 1
			frappe.get_doc({"doctype": "Contact", "first_name": fn, "last_name": ln, "designation": roles[(n + k) % 4], "company_name": p.customer, "custom_role": roles[(n + k) % 4], "custom_last_contact": add_days(TODAY, -R.randint(3, 90)),
				"custom_left_company": 1 if n % 23 == 0 else 0, "custom_new_company": "Moved to a competitor client" if n % 23 == 0 else None,
				"email_ids": [{"email_id": f"{fn.lower()}.{ln.lower()}{n}@demo-client.example", "is_primary": 1}], "phone_nos": [{"phone": f"+91 9{R.randint(100000000, 999999999)}", "is_primary_mobile_no": 1}],
				"links": [{"link_doctype": "Customer", "link_name": p.customer}]}).insert()
	return f"customers={frappe.db.count('Customer')} plants={frappe.db.count('Client Plant')} contacts={frappe.db.count('Contact')}"


@safe("workforce")
def workforce():
	n0 = frappe.db.count("Employee")
	for i in range(18):
		fn, ln = R.choice(FIRST), R.choice(LAST)
		nm = f"{fn} {ln}"
		if frappe.db.exists("Employee", {"employee_name": nm}):
			continue
		wt = "Daily Wage" if i < 13 else ("Output Based" if i < 15 else "Monthly")
		sk = R.choice(["Unskilled", "Semi-skilled", "Skilled", "Skilled"]) if wt != "Monthly" else R.choice(["Supervisor", "Skilled"])
		full = R.random() > 0.12
		rate = {"Unskilled": 600, "Semi-skilled": 750, "Skilled": 950, "Supervisor": 0}[sk] if wt != "Monthly" else 0
		e = frappe.get_doc({"doctype": "Employee", "first_name": fn, "last_name": ln + str(i), "gender": "Male", "date_of_birth": f"199{R.randint(0, 9)}-0{R.randint(1, 9)}-1{R.randint(0, 9)}", "date_of_joining": add_days(TODAY, -R.randint(60, 700)), "company": CO, "status": "Active",
			"custom_worker_type": wt, "custom_skill_level": sk, "custom_daily_rate": rate, "custom_ot_rate": round(rate / 8 * 1.5), "holiday_list": "SVS 2026-27", "department": f"Site Crew - {AB}" if wt != "Monthly" else f"Operations - {AB}",
			"custom_id_number": f"XXXX-XXXX-{5000 + i}" if full else "", "bank_name": "HDFC Bank (Demo)" if full else "", "bank_ac_no": f"5020002{i:04d}" if full else "", "custom_uan": f"1012346{i:05d}" if full else "", "custom_esic_no": f"31002{i:05d}" if full else "",
			"custom_medical_expiry": add_days(TODAY, R.choice([20, 90, 200, 300])) if full else add_days(TODAY, -5), "custom_insurance_expiry": add_days(TODAY, R.choice([15, 25, 120, 250])) if full else None,
			"custom_training_expiry": add_days(TODAY, R.choice([40, 150, 280])), "cell_number": f"98{R.randint(10000000, 99999999)}", "image": "/assets/shivji_valji/images/shivji-logo.png" if full else None})
		e.flags.ignore_mandatory = True
		e.insert()
		frappe.db.set_value("Employee", e.name, "employee_name", nm)
		try:
			frappe.get_doc({"doctype": "Employee Skill Map", "employee": e.name, "employee_skills": [{"skill": R.choice(["Bamboo Frame Specialist", "Tarpaulin Welding", "MS Truss Erection", "Working at Height", "Scaffolding"]), "proficiency": round(R.uniform(0.3, 1), 1)}]}).insert()
		except Exception:
			pass
	# attendance last 30 days
	emps = frappe.get_all("Employee", filters={"custom_worker_type": ["in", ["Daily Wage", "Output Based"]], "status": "Active"}, pluck="name")
	made = 0
	for e in emps:
		for k in range(1, 31):
			d = add_days(TODAY, -k)
			if d.weekday() == 6 or frappe.db.exists("Attendance", {"employee": e, "attendance_date": d}):
				continue
			st = "Present" if R.random() > 0.08 else R.choice(["Absent", "Half Day"])
			a = frappe.get_doc({"doctype": "Attendance", "employee": e, "attendance_date": d, "status": st, "company": CO})
			if st == "Half Day":
				a.half_day_status = "Present"
			a.insert()
			a.submit()
			made += 1
	return f"employees {n0}->{frappe.db.count('Employee')}, attendance +{made}"


if __name__ == "__main__":
	pass


def run():
	prep(); customers(); workforce()
