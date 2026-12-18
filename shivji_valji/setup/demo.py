import os

import frappe
from frappe.utils import add_days, add_months, flt, getdate, nowdate

from shivji_valji.setup.customize import attach

DL = os.environ.get("SV_ASSETS", "/tmp/claude-1000/s/638486172463/scratchpad/dl")
TODAY = getdate(nowdate())
CO = "Shivji Valji Sheds Pvt. Ltd."

# (code, name, group, tracking, rate psf/month, image file, spec)
SHEDS = [
	("SHD-TMP-001", "Monsoon Tarpaulin Shed", "Temporary Sheds", 6, "tarpaulin.jpg", "Treated bamboo frame, 160-200 GSM laminated HDPE / Silpaulin roof, 1:50 slope, heat-welded seams, IS 875 wind-zone anchoring. Span up to ~12 m. Erection min. 72 hrs."),
	("SHD-TMP-002", "Hybrid Shed (MS + Tarpaulin)", "Temporary Sheds", 9, "hybrid.jpg", "MS frame with tarpaulin roof for spans beyond bamboo limits."),
	("SHD-TMP-003", "PVC Shed", "Temporary Sheds", 8, "pvc.jpeg", "PVC-covered temporary structure for storage and events."),
	("SHD-TMP-004", "Warehouse & Storage Shed", "Temporary Sheds", 11, "warehouse.jpg", "Temporary warehouse sheds for overflow storage."),
	("SHD-PRM-001", "PEB Shed (Pre-Engineered)", "Permanent & Industrial Sheds", 18, "peb.png", "Multi-gable, mono-slope, lean-to, flat roof, mezzanine, crane-provision configurations, customised per site."),
	("SHD-PRM-002", "MS Wide Span Shed", "Permanent & Industrial Sheds", 14, "mstruss.jpg", "Mild steel truss wide-span industrial shed."),
	("SHD-PRM-003", "Iron & Metal Shed", "Permanent & Industrial Sheds", 12, "metal.jpg", "Iron and metal fabricated industrial shed."),
	("SHD-PRM-004", "GI Sheet Shed", "Permanent & Industrial Sheds", 10, "gi.jpg", "Galvanised iron sheet roofed shed."),
	("SHD-PRM-005", "Tin Shed", "Permanent & Industrial Sheds", 7, "tin.jpg", "Economical tin-roof shed for agri and labour use."),
	("SHD-SPL-001", "German Hanger Tent", "Specialty Structures", 22, "german.jpg", "German hangar tents for events, exhibitions and large temporary spans."),
	("SHD-SPL-002", "Dome Shed", "Specialty Structures", 28, "dome.jpg", "Dome structures for events and large-span storage."),
]
# (code, name, group, tracking, uom, image, spec)
MATERIALS = [
	("MAT-SER-001", "MS Truss 12m", "Reusable Material", "Serialised Reusable", "Nos", "mstruss.jpg", "Serialised steel truss, 12 m span."),
	("MAT-BLK-001", "Treated Bamboo Pole 6m", "Reusable Material", "Bulk Reusable", "Nos", "bamboo.jpg", "Treated bamboo pole for temporary frames."),
	("MAT-BLK-002", "HDPE Tarpaulin 200 GSM", "Reusable Material", "Bulk Reusable", "Kg", "tarp-mat.jpg", "Laminated HDPE roofing, 200 GSM."),
	("MAT-BLK-003", "GI Roofing Sheet 0.5mm", "Reusable Material", "Bulk Reusable", "Nos", "gisheet-mat.jpg", "Galvanised roofing sheet."),
	("MAT-CON-001", "Binding Wire & Fasteners Kit", "Consumables", "Consumable", "Nos", None, "Consumables expensed to shed."),
]
# name, group-parent, industry, tier, logo, gst state code, pan(demo)
CUSTOMERS = [
	("JSW Steel Ltd", "JSW Group", "Steel", "A - Key Account", "cl-jsw.webp", "29", "AAACJ0001A"),
	("Tata Chemicals Ltd", "Tata Group", "Chemicals", "A - Key Account", "cl-tata.webp", "24", "AAACT0002B"),
	("Reliance Industries Ltd", "Reliance Group", "Oil & Gas", "A - Key Account", "cl-reliance.webp", "24", "AAACR0003C"),
	("Adani Ports & SEZ Ltd", "Adani Group", "Ports & Shipping", "A - Key Account", "cl-adani.webp", "24", "AAACA0004D"),
	("Aditya Birla Chemicals Ltd", "Aditya Birla Group", "Chemicals", "B - Growth", "cl-aditya-birla.webp", "27", "AAACA0005E"),
	("Asahi India Glass Ltd", None, "Glass", "B - Growth", "cl-ais.webp", "06", "AAACA0006F"),
	("Hindustan Coca-Cola Beverages Pvt Ltd", None, "Beverages", "B - Growth", "cl-coca-cola.webp", "27", "AAACH0007G"),
	("IRB Infrastructure Developers Ltd", None, "Infrastructure", "B - Growth", "cl-irb.webp", "27", "AAACI0008H"),
	("Reliance Jio Infocomm Ltd", "Reliance Group", "Telecom", "B - Growth", "cl-jio.webp", "27", "AAACR0009J"),
	("Shree Renuka Sugars Ltd", None, "Sugar", "B - Growth", "cl-shree-renuka-sugar.webp", "29", "AAACS0010K"),
	("Larsen & Toubro Ltd", None, "Construction", "A - Key Account", "cl-lt.jpg", "27", "AAACL0011L"),
	("DCM Shriram Ltd", None, "Agriculture", "C - Transactional", "cl-dcm.jpg", "08", "AAACD0012M"),
]
# customer, plant, city, state, industry-use, km, head, proc, accts
PLANTS = [
	("JSW Steel Ltd", "Vijayanagar Works", "Toranagallu", "Karnataka", 1050, "S. Rao"), ("JSW Steel Ltd", "Dolvi Works", "Dolvi", "Maharashtra", 95, "A. Patil"),
	("Tata Chemicals Ltd", "Mithapur Works", "Mithapur", "Gujarat", 880, "K. Joshi"),
	("Reliance Industries Ltd", "Jamnagar Refinery", "Jamnagar", "Gujarat", 790, "V. Mehta"), ("Reliance Industries Ltd", "Dahej Complex", "Dahej", "Gujarat", 410, "P. Desai"),
	("Adani Ports & SEZ Ltd", "Mundra Port", "Mundra", "Gujarat", 840, "R. Shah"),
	("Aditya Birla Chemicals Ltd", "Taloja Plant", "Taloja", "Maharashtra", 35, "N. Kulkarni"),
	("Asahi India Glass Ltd", "Roorkee Plant", "Roorkee", "Uttarakhand", 1450, "D. Singh"),
	("Hindustan Coca-Cola Beverages Pvt Ltd", "Pune Bottling Plant", "Pune", "Maharashtra", 150, "M. Iyer"),
	("IRB Infrastructure Developers Ltd", "Mumbai-Pune Expressway Depot", "Khopoli", "Maharashtra", 75, "T. Gaikwad"),
	("Reliance Jio Infocomm Ltd", "Navi Mumbai Data Centre", "Navi Mumbai", "Maharashtra", 25, "C. Nair"),
	("Shree Renuka Sugars Ltd", "Athani Sugar Mill", "Athani", "Karnataka", 520, "B. Naik"),
	("Larsen & Toubro Ltd", "Hazira Works", "Surat", "Gujarat", 290, "J. Thakkar"), ("Larsen & Toubro Ltd", "Coastal Road Project Site", "Mumbai", "Maharashtra", 8, "G. Kadam"),
	("DCM Shriram Ltd", "Kota Agri Unit", "Kota", "Rajasthan", 1000, "H. Sharma"),
]
STATE_CODES = {"Karnataka": "29", "Maharashtra": "27", "Gujarat": "24", "Uttarakhand": "05", "Rajasthan": "08"}
HSN = {"MAT-SER-001": "730890", "MAT-BLK-001": "140190", "MAT-BLK-002": "392010", "MAT-BLK-003": "721049", "MAT-CON-001": "721710"}
ROLES = ["Decision Maker", "Procurement", "Plant Head", "Accounts"]
OWNERS = ["administrator", "sales.owner1@shivji-poc.local", "sales.owner2@shivji-poc.local"]


def gstin(state, pan):
	chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
	base = f"{state}{pan}1Z"
	tot = 0
	for i, c in enumerate(base):
		v = chars.index(c) * (1 if i % 2 == 0 else 2)
		tot += v // 36 + v % 36
	return base + chars[(36 - tot % 36) % 36]


def run():
	frappe.flags.in_demo = True
	frappe.set_user("Administrator")
	users()
	items()
	customers()
	plants_contacts()
	leads()
	costing_quotes()
	orders_sheds()
	invoices()
	frappe.db.commit()
	print("demo done")


def users():
	for i, nm in enumerate(["Sales Owner One", "Sales Owner Two"], 1):
		em = f"sales.owner{i}@shivji-poc.local"
		if not frappe.db.exists("User", em):
			frappe.get_doc({"doctype": "User", "email": em, "first_name": nm.split()[0] + " " + nm.split()[1], "last_name": nm.split()[2], "send_welcome_email": 0,
				"roles": [{"role": r} for r in ("Sales Manager", "Sales User", "Accounts User")]}).insert(ignore_permissions=True)
	OWNERS[0] = "Administrator"


def items():
	if not frappe.db.exists("UOM", "Sq Ft-Month"):
		frappe.get_doc({"doctype": "UOM", "uom_name": "Sq Ft-Month"}).insert()
	for code, name, grp, rate, img, spec in SHEDS:
		if frappe.db.exists("Item", code):
			continue
		it = frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": name, "item_group": grp, "stock_uom": "Sq Ft-Month", "is_stock_item": 0,
			"custom_tracking": "Rentable Shed Product", "gst_hsn_code": "997212", "description": spec, "custom_spec": spec, "standard_rate": rate}).insert()
		attach("Item", it.name, "image", f"{DL}/{img}", f"{code}{os.path.splitext(img)[1]}")
	for code, name, grp, trk, uom, img, spec in MATERIALS:
		if frappe.db.exists("Item", code):
			continue
		d = {"doctype": "Item", "item_code": code, "item_name": name, "item_group": grp, "stock_uom": uom, "is_stock_item": 0 if trk == "Consumable" else 1,
			"custom_tracking": trk, "description": spec, "custom_spec": spec, "gst_hsn_code": HSN[code]}
		if code == "MAT-BLK-002":
			d["uoms"] = [{"uom": "Kg", "conversion_factor": 1}, {"uom": "Nos", "conversion_factor": 25}]
		it = frappe.get_doc(d).insert()
		if img:
			attach("Item", it.name, "image", f"{DL}/{img}", f"{code}{os.path.splitext(img)[1]}")


def customers():
	for name, grp, ind, tier, logo, sc, pan in CUSTOMERS:
		if grp and not frappe.db.exists("Customer", grp):
			g = frappe.get_doc({"doctype": "Customer", "customer_name": grp, "customer_type": "Company", "customer_group": "Group Client",
				"territory": "India", "industry": ind, "custom_account_tier": tier}).insert()
		if frappe.db.exists("Customer", name):
			continue
		c = frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": "Company", "customer_group": "Legal Entity", "territory": "India",
			"industry": ind, "custom_account_tier": tier, "custom_group_client": grp, "custom_approved_by": "Administrator", "custom_health": "Green",
			"gstin": gstin(sc, pan), "gst_category": "Registered Business", "custom_last_contact": add_days(TODAY, -(len(name) % 20))})
		c.flags.ignore_mandatory = True
		c.insert()
		attach("Customer", c.name, "image", f"{DL}/{logo}", f"client-{c.name[:20].replace(' ', '-')}{os.path.splitext(logo)[1]}")


def plants_contacts():
	for i, (cust, plant, city, state, km, head) in enumerate(PLANTS):
		if frappe.db.exists("Client Plant", {"customer": cust, "plant_name": plant}):
			continue
		ind = frappe.db.get_value("Customer", cust, "industry")
		cg = frappe.db.get_value("Customer", cust, "gstin") or ""
		frappe.get_doc({"doctype": "Client Plant", "customer": cust, "plant_name": plant, "city": city, "state": state, "industry": ind, "distance_from_yard_km": km,
			"gstin": gstin(STATE_CODES[state], cg[2:12] or "AAACX0000A"), "account_tier": frappe.db.get_value("Customer", cust, "custom_account_tier"),
			"relationship_owner": OWNERS[i % 3], "plant_head": head, "procurement_contact": f"Procurement - {plant}", "accounts_contact": f"Accounts - {plant}",
			"last_contact_date": add_days(TODAY, -(i * 3 + 2)), "address": f"{plant}, {city}, {state}"}).insert()
	seen = set()
	for i, (cust, plant, city, state, km, head) in enumerate(PLANTS):
		if cust in seen:
			continue
		seen.add(cust)
		cn = f"{head} - {cust}"
		if frappe.db.exists("Contact", cn):
			continue
		frappe.get_doc({"doctype": "Contact", "first_name": head, "designation": ROLES[i % 4], "company_name": cust,
			"email_ids": [{"email_id": f"contact{i}@demo-client.example", "is_primary": 1}],
			"phone_nos": [{"phone": f"+91 98{i:02d}0 1{i:04d}", "is_primary_mobile_no": 1}],
			"links": [{"link_doctype": "Customer", "link_name": cust}]}).insert()


LEADS = [
	("Pune Cold Storage Co", "Pune", "Maharashtra", "Warehousing & Logistics", "Website", "SHD-TMP-004", 6000, 1200000, "English", "Tier 2 - Site visit in 7 days", "Need temporary warehouse shed of 6000 sq ft in Chakan for 6 months."),
	("Nashik Agro Exports", "Nashik", "Maharashtra", "Agriculture", "WhatsApp", "SHD-TMP-001", 1800, 250000, "Marathi", "Tier 3 - Remote qualification", "Dwarf shed pahije, 2 mahine sathi, kanda storage sathi."),
	("Ahmedabad Textile Park", "Ahmedabad", "Gujarat", "Manufacturing", "Referral", "SHD-PRM-001", 25000, 9000000, "Gujarati", "Tier 1 - Site visit in 2 days", "PEB shed with crane provision for new line, 25000 sq ft."),
	("Hyderabad Metro Contractor", "Hyderabad", "Telangana", "Construction", "Tender Portal", "SHD-PRM-002", 12000, 4500000, "English", "Tier 1 - Site visit in 2 days", "Tender for MS wide span shed for casting yard, 12000 sq ft, 8 months."),
	("Surat Events Pvt Ltd", "Surat", "Gujarat", "Construction", "Phone", "SHD-SPL-001", 15000, 3300000, "Hindi", "Tier 2 - Site visit in 7 days", "Exhibition ke liye German hangar tent chahiye 15000 sq ft, 10 din."),
	("Kolhapur Sugar Cooperative", "Kolhapur", "Maharashtra", "Sugar", "Email", "SHD-TMP-002", 9000, 2100000, "English", "Tier 2 - Site visit in 7 days", "Hybrid shed for bagasse storage before crushing season."),
	("Chennai Port Logistics", "Chennai", "Tamil Nadu", "Ports & Shipping", "Website", "SHD-TMP-004", 20000, 6800000, "English", "Tier 1 - Site visit in 2 days", "Temporary container-freight storage, 20000 sq ft for 5 months."),
	("Bhopal Cement Works", "Bhopal", "Madhya Pradesh", "Cement", "Referral", "SHD-PRM-004", 7000, 1500000, "Hindi", "Tier 3 - Remote qualification", "GI sheet shed for packing section."),
]


def leads():
	for i, (co, city, st, ind, src, prod, area, val, lang, tier, word) in enumerate(LEADS):
		if frappe.db.exists("Lead", {"company_name": co}):
			continue
		frappe.get_doc({"doctype": "Lead", "first_name": co.split()[0], "last_name": "Enquiry", "company_name": co, "city": city, "state": st, "country": "India", "industry": ind,
			"utm_source": src, "custom_product": prod, "custom_area_sqft": area, "custom_est_value": val, "custom_language": lang, "custom_tier": tier,
			"custom_wording": word, "email_id": f"enquiry{i}@demo-lead.example", "status": ["Lead", "Open", "Replied", "Opportunity"][i % 4],
			"lead_owner": OWNERS[i % 3]}).insert()


# customer, plant, item, area, months, cost params
COST = [
	("Reliance Industries Ltd", "Jamnagar Refinery", "SHD-TMP-001", 8000, 4, 40, 3, 0),
	("Tata Chemicals Ltd", "Mithapur Works", "SHD-PRM-003", 15000, 12, 140, 5, 0),
	("Aditya Birla Chemicals Ltd", "Taloja Plant", "SHD-TMP-002", 6000, 6, 85, 4, 0),
	("Hindustan Coca-Cola Beverages Pvt Ltd", "Pune Bottling Plant", "SHD-TMP-004", 10000, 6, 95, 4, 0),
	("Larsen & Toubro Ltd", "Hazira Works", "SHD-PRM-002", 20000, 9, 170, 6, 0),
]


def plant_of(cust, plant):
	return frappe.db.get_value("Client Plant", {"customer": cust, "plant_name": plant}, "name")


def costing_quotes():
	for i, (cust, plant, item, area, mths, pc, _, _) in enumerate(COST):
		if frappe.db.exists("Rental Costing", {"customer": cust, "product": item}):
			continue
		p = plant_of(cust, plant)
		rc = frappe.get_doc({"doctype": "Rental Costing", "customer": cust, "plant": p, "product": item, "area_sqft": area, "period_months": mths, "purchase_cost_psf": pc,
			"mob_demob": area * 1.5, "labour": area * 3.2, "transport": area * 2.1, "consumables": area * 0.6, "site_overhead_monthly": 15000 + area * 0.4})
		rc.insert()
		rate = [rc.target_price_psf_pm, rc.floor_price_psf_pm + 0.2, rc.target_price_psf_pm * 1.05, rc.target_price_psf_pm - 0.1, rc.floor_price_psf_pm - 0.5][i]
		rc.quoted_rate_psf_pm = round(rate + (0.01 if i in (0, 2) else 0), 2)
		rc.deviation_reason = "Competitive reverse auction - L1 matched" if i in (1, 3, 4) else ""
		rc.save()
		q = frappe.get_doc({"doctype": "Quotation", "quotation_to": "Customer", "party_name": cust, "company": CO, "transaction_date": add_days(TODAY, -i * 4),
			"valid_till": add_days(TODAY, 30 - i * 4), "custom_plant": p, "custom_rental_costing": rc.name, "order_type": "Sales",
			"items": [{"item_code": item, "qty": area * mths, "rate": rc.quoted_rate_psf_pm, "uom": "Sq Ft-Month"}]})
		q.insert()
		if i < 3:
			q.submit()
		rc.db_set("quotation", q.name)


# cust, plant, item, area, months, start offset(days from today), rate, stage
ORDERS = [
	("JSW Steel Ltd", "Dolvi Works", "SHD-TMP-001", 12000, 4, -85, 6.5, "Mutually Approved"),
	("JSW Steel Ltd", "Vijayanagar Works", "SHD-PRM-002", 30000, 12, -200, 14.2, "Mutually Approved"),
	("Reliance Industries Ltd", "Jamnagar Refinery", "SHD-TMP-001", 8000, 4, -108, 6.2, "Mutually Approved"),
	("Reliance Industries Ltd", "Dahej Complex", "SHD-PRM-001", 25000, 18, -60, 19.0, "Final PO"),
	("Tata Chemicals Ltd", "Mithapur Works", "SHD-PRM-003", 15000, 12, -150, 12.4, "Mutually Approved"),
	("Adani Ports & SEZ Ltd", "Mundra Port", "SHD-TMP-004", 18000, 6, -168, 11.0, "Amended"),
	("Aditya Birla Chemicals Ltd", "Taloja Plant", "SHD-TMP-002", 6000, 6, -150, 9.3, "Mutually Approved"),
	("Hindustan Coca-Cola Beverages Pvt Ltd", "Pune Bottling Plant", "SHD-TMP-004", 10000, 6, -40, 11.4, "Mutually Approved"),
	("Shree Renuka Sugars Ltd", "Athani Sugar Mill", "SHD-TMP-002", 9000, 8, -120, 9.0, "Mutually Approved"),
	("Larsen & Toubro Ltd", "Coastal Road Project Site", "SHD-TMP-003", 5000, 5, -130, 8.2, "Mutually Approved"),
	("Larsen & Toubro Ltd", "Hazira Works", "SHD-PRM-002", 20000, 9, -20, 14.8, "Returned with Comments"),
	("Asahi India Glass Ltd", "Roorkee Plant", "SHD-PRM-004", 7000, 10, -90, 10.5, "Mutually Approved"),
	("DCM Shriram Ltd", "Kota Agri Unit", "SHD-PRM-005", 4000, 3, -95, 7.1, "Mutually Approved"),
	("IRB Infrastructure Developers Ltd", "Mumbai-Pune Expressway Depot", "SHD-SPL-001", 9000, 3, -70, 23.0, "Draft PO"),
]


def orders_sheds():
	for i, (cust, plant, item, area, mths, off, rate, stage) in enumerate(ORDERS):
		p = plant_of(cust, plant)
		if frappe.db.exists("Sales Order", {"customer": cust, "custom_plant": p, "po_no": f"DEMO-PO-{i+1:03d}"}):
			continue
		start = add_days(TODAY, off)
		end = add_months(start, mths)
		so = frappe.get_doc({"doctype": "Sales Order", "customer": cust, "company": CO, "transaction_date": add_days(start, -7), "delivery_date": end if end > TODAY else add_days(TODAY, 1),
			"po_no": f"DEMO-PO-{i+1:03d}", "po_date": add_days(start, -9), "custom_plant": p, "custom_po_stage": stage, "custom_contract_start": start, "custom_contract_end": end,
			"custom_pending_with": "Client Procurement" if stage in ("Draft PO", "Returned with Comments") else "",
			"custom_handover_signed": 1 if stage in ("Mutually Approved", "Amended", "Final PO") else 0,
			"items": [{"item_code": item, "qty": area * mths, "rate": rate, "uom": "Sq Ft-Month", "delivery_date": end if end > TODAY else add_days(TODAY, 1)}],
			"custom_billing_schedule": [
				{"milestone": "Advance", "trigger_type": "Date", "due_date": add_days(start, -3), "percent": 20, "amount": area * mths * rate * 0.2, "invoiced": 1},
				{"milestone": "Monthly Instalment", "trigger_type": "Date", "due_date": add_months(start, 1), "percent": 70, "amount": area * mths * rate * 0.7},
				{"milestone": "Completion", "trigger_type": "Event", "percent": 10, "amount": area * mths * rate * 0.1},
			]})
		so.flags.ignore_mandatory = True
		so.insert()
		if stage not in ("Draft PO", "Returned with Comments"):
			so.submit()
		if stage in ("Draft PO", "Returned with Comments"):
			continue
		status = "Live" if end >= TODAY else "Extension"
		sh = frappe.get_doc({"doctype": "Shed", "shed_name": f"{plant.split()[0]} {frappe.db.get_value('Item', item, 'item_name')}", "status": status, "product": item, "customer": cust,
			"plant": p, "sales_order": so.name, "owner_user": OWNERS[i % 3], "area_sqft": area, "start_date": start, "end_date": end if end >= TODAY else add_days(TODAY, 12 + i),
			"monthly_rate_psf": rate, "condition": ["Good", "Fair", "Needs Repair"][i % 3], "decision": "Pending" if (end - TODAY).days <= 60 else "",
			"extensions": 1 if end < TODAY else 0, "cost_to_date": area * rate * 0.55 * max((TODAY - start).days / 30, 0.5),
			"repairs": [{"repair_date": add_days(start, 25), "cause": "Wind damage to roof sheeting", "labour_cost": 4200, "material_cost": 9800, "billable": 0}] if i % 3 == 0 else []})
		sh.insert()


def invoices():
	from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice

	reasons = ["Portal Upload Pending", "Documents Missing", "Dispute", "PO Pending"]
	n = 0
	for so in frappe.get_all("Sales Order", filters={"docstatus": 1, "po_no": ["like", "DEMO-PO-%"]}, fields=["name", "custom_plant"], limit=8, order_by="creation"):
		if frappe.db.exists("Sales Invoice Item", {"sales_order": so.name}):
			continue
		si = make_sales_invoice(so.name)
		si.custom_plant = so.custom_plant
		si.custom_stuck_reason = reasons[n % 4] if n % 2 == 0 else ""
		si.posting_date = add_days(TODAY, -(20 + n * 9))
		si.due_date = add_days(si.posting_date, 30)
		si.set_posting_time = 1
		area = frappe.db.get_value("Shed", {"sales_order": so.name}, "area_sqft")
		for it in si.items:
			it.qty = area or 1
		si.flags.ignore_mandatory = True
		si.insert()
		si.submit()
		n += 1
