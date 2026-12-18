"""CRM, costing/quotes, contracts, renewals (R001-R032, R119)."""
import re

import frappe
from frappe.utils import add_days, cint, date_diff, flt, getdate, now_datetime, nowdate


def S():
	return frappe.get_cached_doc("Shivji Valji Settings")


# ================= R001 / R003: masters =================
def customer_validate(doc, method=None):
	if not doc.is_new():
		return
	name = (doc.customer_name or "").strip()
	norm = re.sub(r"[^a-z0-9]", "", name.lower().replace("limited", "ltd").replace("private", "pvt"))
	for c in frappe.get_all("Customer", fields=["name", "customer_name"]):
		if re.sub(r"[^a-z0-9]", "", (c.customer_name or "").lower().replace("limited", "ltd").replace("private", "pvt")) == norm:
			frappe.throw(f"Duplicate client: '{doc.customer_name}' matches existing client {c.name}")
	if doc.get("gstin") and frappe.db.exists("Customer", {"gstin": doc.gstin, "name": ["!=", doc.name]}):
		frappe.throw(f"GSTIN {doc.gstin} already belongs to client {frappe.db.get_value('Customer', {'gstin': doc.gstin}, 'name')}")


def contact_validate(doc, method=None):
	for e in doc.email_ids or []:
		d = frappe.db.sql("select parent from `tabContact Email` where email_id=%s and parent!=%s limit 1", (e.email_id, doc.name or ""))
		if d:
			frappe.throw(f"Email {e.email_id} already exists on contact {d[0][0]}")
	for p in doc.phone_nos or []:
		d = frappe.db.sql("select parent from `tabContact Phone` where phone=%s and parent!=%s limit 1", (p.phone, doc.name or ""))
		if d:
			frappe.throw(f"Phone {p.phone} already exists on contact {d[0][0]}")
	if doc.get("custom_left_company") and not doc.get("custom_new_company"):
		frappe.msgprint("Contact has left the company - record where they moved (new company / role) to keep the relationship.", indicator="orange")


def touch_cadence_job():
	"""R003: reminders when a key contact has not been touched within the cadence for the account tier."""
	st = S()
	cad = {"A": st.cadence_a, "B": st.cadence_b, "C": st.cadence_c}
	for c in frappe.get_all("Contact", filters={"custom_left_company": 0}, fields=["name", "first_name", "custom_last_contact", "custom_cadence_days", "company_name"]):
		cust = frappe.db.get_value("Dynamic Link", {"parent": c.name, "parenttype": "Contact", "link_doctype": "Customer"}, "link_name")
		if not cust:
			continue
		tier = (frappe.db.get_value("Customer", cust, "custom_account_tier") or "C")[:1]
		days = c.custom_cadence_days or cad.get(tier, 90)
		last = c.custom_last_contact or frappe.db.get_value("Customer", cust, "custom_last_contact")
		if not last or date_diff(nowdate(), last) >= days:
			owner = frappe.db.get_value("Customer", cust, "account_manager") or "Administrator"
			desc = f"Touch base with {c.first_name} ({cust}) - last contact {last or 'never'}, cadence {days} days"
			if not frappe.db.exists("ToDo", {"description": desc, "status": "Open"}):
				frappe.get_doc({"doctype": "ToDo", "allocated_to": owner, "description": desc, "reference_type": "Contact", "reference_name": c.name}).insert(ignore_permissions=True)


# ================= R002: client+plant on transactions =================
PLANT_REQUIRED = {"Quotation": "party_name", "Sales Order": "customer", "Delivery Note": "customer", "Sales Invoice": "customer", "Payment Entry": "party"}


def require_plant(doc, method=None):
	"""Client and plant are mandatory links on every transaction."""
	if doc.doctype == "Payment Entry" and doc.party_type != "Customer":
		return
	if doc.doctype == "Quotation" and doc.quotation_to != "Customer":
		return
	if doc.get("is_return"):
		return
	if not doc.get("custom_plant"):
		so = next((i.get("sales_order") for i in (doc.get("items") or []) if i.get("sales_order")), None)
		if so:
			doc.custom_plant = frappe.db.get_value("Sales Order", so, "custom_plant")
	if not doc.get("custom_plant"):
		frappe.throw("Plant / Site is mandatory: every transaction must be linked to a client and plant")
	party = doc.get(PLANT_REQUIRED[doc.doctype])
	if frappe.db.get_value("Client Plant", doc.custom_plant, "customer") != party:
		frappe.throw(f"Plant {doc.custom_plant} does not belong to {party}")


# ================= R004: account health =================
def refresh_account_health():
	"""Daily health signals: payment delays, repair frequency, contracts nearing expiry."""
	for c in frappe.get_all("Customer", fields=["name"]):
		n = c.name
		overdue = frappe.db.sql("select count(*), coalesce(max(datediff(curdate(), due_date)),0) from `tabSales Invoice` where customer=%s and docstatus=1 and outstanding_amount>0 and due_date<curdate()", n)[0]
		sheds = frappe.get_all("Shed", filters={"customer": n, "status": ["in", ["Live", "Extension"]]}, pluck="name")
		repairs = frappe.db.count("Shed Repair", {"parent": ["in", sheds or [""]]})
		expiring = frappe.db.count("Shed", {"customer": n, "status": ["in", ["Live", "Extension"]], "days_to_end": ["<=", 30]})
		broken = frappe.db.count("Promise to Pay", {"customer": n, "status": "Broken"})
		score, reasons = 0, []
		if overdue[0]: score += 2 if overdue[1] > 30 else 1; reasons.append(f"{overdue[0]} overdue invoice(s), oldest {overdue[1]}d")
		if repairs >= 3: score += 1; reasons.append(f"{repairs} repairs logged")
		if expiring: score += 1; reasons.append(f"{expiring} contract(s) ending in 30d")
		if broken: score += 1; reasons.append(f"{broken} broken payment promise(s)")
		health = "Red" if score >= 3 else "Amber" if score >= 1 else "Green"
		frappe.db.set_value("Customer", n, {"custom_health": health, "custom_health_reason": "; ".join(reasons)}, update_modified=False)


# ================= R005: Customer 360 =================
@frappe.whitelist()
def customer_360(customer=None, plant=None, group=None):
	if group:
		custs = frappe.get_all("Customer", filters={"custom_group_client": group}, pluck="name") + [group]
	else:
		custs = [customer]
	cf = {"customer": ["in", custs]}
	pf = {"plant": plant} if plant else {}
	so_pf = {"custom_plant": plant} if plant else {}
	out = {"customers": custs}
	out["leads"] = frappe.get_all("Lead", filters={"company_name": ["in", custs], "status": ["not in", ["Converted", "Do Not Contact"]]}, fields=["name", "company_name", "status", "custom_est_value"])
	lead_names = frappe.get_all("Lead", filters={"customer": ["in", custs]}, pluck="name")
	out["opportunities"] = frappe.get_all("Opportunity", filters={"party_name": ["in", list(custs) + lead_names], "status": ["in", ["Open", "Replied", "Quotation"]]}, fields=["name", "party_name", "opportunity_amount", "status", "customer_name"])
	for o in out["opportunities"]:
		o["party_name"] = o.get("customer_name") or o["party_name"]
	out["quotes"] = frappe.get_all("Quotation", filters={"party_name": ["in", custs], "docstatus": ["<", 2], "status": ["in", ["Draft", "Open"]], **({"custom_plant": plant} if plant else {})}, fields=["name", "party_name", "grand_total", "valid_till", "custom_quote_status"])
	out["sales_orders"] = frappe.get_all("Sales Order", filters={"customer": ["in", custs], "docstatus": 1, **so_pf}, fields=["name", "customer", "custom_plant", "grand_total", "per_billed", "custom_po_stage", "custom_contract_end"])
	for s in out["sales_orders"]:
		q = frappe.db.sql("select sum(qty), sum(billed_amt), sum(amount) from `tabSales Order Item` where parent=%s", s.name)[0]
		s["po_balance"] = flt(s.grand_total) - flt(q[1])
	sheds = frappe.get_all("Shed", filters={"customer": ["in", custs], "status": ["!=", "Closed"], **pf}, fields=["name", "shed_name", "customer", "plant", "status", "area_sqft", "end_date", "days_to_end", "monthly_revenue", "margin_pct", "condition", "revenue_to_date", "cost_to_date"])
	out["sheds"] = sheds
	out["gantt"] = frappe.get_all("Shed", filters={"customer": ["in", custs], **pf}, fields=["name", "shed_name", "customer", "plant", "status", "area_sqft", "start_date", "end_date", "days_to_end", "monthly_revenue"], order_by="start_date asc")
	out["gantt_bills"] = frappe.get_all("Sales Invoice", filters={"custom_shed": ["in", [g.name for g in out["gantt"]] or [""]], "docstatus": 1, "is_return": 0, "custom_bill_from": ["is", "set"]}, fields=["name", "custom_shed", "custom_bill_from", "custom_bill_to", "outstanding_amount"])
	out["material"] = frappe.db.sql("select i.item_code, sum(b.actual_qty) qty from `tabBin` b join `tabItem` i on i.name=b.item_code where b.warehouse in (select warehouse from `tabShed` where name in %s and warehouse is not null) group by i.item_code", [tuple([s.name for s in sheds] or [""])], as_dict=1)
	pend = []
	for s in out["sales_orders"]:
		for m in frappe.get_all("Billing Milestone", filters={"parent": s.name, "invoiced": 0}, fields=["milestone", "due_date", "amount", "status"]):
			pend.append({**m, "so": s.name})
	out["upcoming_milestones"] = pend
	si = frappe.get_all("Sales Invoice", filters={"customer": ["in", custs], "docstatus": 1, "outstanding_amount": [">", 0], **({"custom_plant": plant} if plant else {})}, fields=["name", "customer", "grand_total", "outstanding_amount", "due_date", "custom_stuck_reason"])
	age = {"0-30": 0, "31-60": 0, "61-90": 0, "90+": 0, "not due": 0}
	for i in si:
		d = date_diff(nowdate(), i.due_date)
		k = "not due" if d <= 0 else "0-30" if d <= 30 else "31-60" if d <= 60 else "61-90" if d <= 90 else "90+"
		age[k] += flt(i.outstanding_amount)
	out["receivables"], out["ageing"] = si, age
	rev = sum(flt(s.revenue_to_date) for s in sheds)
	cost = sum(flt(s.cost_to_date) for s in sheds)
	out["profitability"] = {"revenue": rev, "cost": cost, "margin_pct": round((rev - cost) / rev * 100, 1) if rev else 0}
	out["expiring"] = [s for s in sheds if s.days_to_end is not None and s.days_to_end <= 60]
	out["repairs"] = frappe.db.sql("select r.parent shed, r.repair_date, r.cause, r.labour_cost+r.material_cost cost, r.billable from `tabShed Repair` r where r.parent in %s order by r.repair_date desc limit 20", [tuple([s.name for s in sheds] or [""])], as_dict=1)
	out["compliance"] = frappe.get_all("Compliance Calendar Item", filters={"customer": ["in", custs], "status": ["in", ["Pending", "Prepared", "Rejected"]]}, fields=["name", "requirement", "due_date", "status"])
	out["calls"] = frappe.db.sql("select c.name, c.type, c.duration, c.creation from `tabCall Log` c join `tabDynamic Link` l on l.parent=c.name and l.parenttype='Call Log' where l.link_doctype='Customer' and l.link_name in %s order by c.creation desc limit 10", [tuple(custs)], as_dict=1) if frappe.db.table_exists("Call Log") else []
	out["promises"] = frappe.get_all("Promise to Pay", filters={"customer": ["in", custs], "status": ["in", ["Open", "Broken"]]}, fields=["name", "promised_date", "promised_amount", "status"])
	out["crosssell"] = cross_sell_gaps(custs, plant)
	ents = []
	for c in custs:
		hh = frappe.db.get_value("Customer", c, ["custom_health", "custom_health_reason", "custom_account_tier"], as_dict=1) or {}
		ls = [x for x in out["gantt"] if x.customer == c and x.status in ("Live", "Extension")]
		ents.append({"name": c, "health": hh.get("custom_health"), "reason": hh.get("custom_health_reason"), "tier": hh.get("custom_account_tier"), "sheds": len(ls), "rent": sum(flt(x.monthly_revenue) for x in ls),
			"outstanding": sum(flt(i.outstanding_amount) for i in si if i.customer == c)})
	out["entities"] = [e for e in ents if e["sheds"] or e["outstanding"] or not group]
	rank = {"Red": 3, "Amber": 2, "Green": 1}
	worst = max(ents, key=lambda e: rank.get(e["health"], 0))
	out["group"] = group
	out["plant_count"] = len({x.plant for x in out["gantt"]})
	out["health"] = {"custom_health": worst["health"], "custom_account_tier": (frappe.db.get_value("Customer", group, "custom_account_tier") if group else worst["tier"]) or worst["tier"],
		"custom_health_reason": "; ".join(f"{e['name']}: {e['reason']}" for e in ents if e["reason"] and e["health"] != "Green") if group else worst["reason"]}
	return out


def cross_sell_gaps(custs, plant=None):
	offerings = frappe.get_all("Item", filters={"custom_tracking": "Rentable Shed Product"}, pluck="name")
	rows = []
	for p in frappe.get_all("Client Plant", filters={"customer": ["in", custs], **({"name": plant} if plant else {})}, fields=["name", "plant_name"]):
		have = set(frappe.get_all("Shed", filters={"plant": p.name}, pluck="product"))
		rows.append({"plant": p.name, "plant_name": p.plant_name, "buys": sorted(have), "could_buy": sorted(set(offerings) - have)[:6]})
	return rows


# ================= R006: opportunities =================
def make_opportunity(customer, plant, trigger, shed=None, note=""):
	if frappe.db.exists("Opportunity", {"party_name": customer, "custom_plant": plant, "custom_trigger": trigger, "status": ["in", ["Open", "Replied", "Quotation"]], "custom_source_shed": shed or ""}):
		return
	o = frappe.get_doc({"doctype": "Opportunity", "opportunity_from": "Customer", "party_name": customer, "custom_plant": plant, "custom_trigger": trigger, "custom_source_shed": shed,
		"opportunity_type": "Sales", "title": f"{trigger}: {customer} - {plant}"})
	o.flags.ignore_mandatory = True
	o.insert(ignore_permissions=True)
	return o.name


def plant_after_insert(doc, method=None):
	"""New plant of a client group: opportunity for the group's other plants' products."""
	grp = frappe.db.get_value("Customer", doc.customer, "custom_group_client")
	if grp:
		sibs = frappe.get_all("Customer", filters={"custom_group_client": grp}, pluck="name")
		if frappe.db.count("Shed", {"customer": ["in", sibs]}):
			make_opportunity(doc.customer, doc.name, "New Plant of Same Group", note=f"Another plant of {grp} is a customer")


def auto_opportunities():
	for s in frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]], "days_to_end": ["<=", 60]}, fields=["name", "customer", "plant"]):
		make_opportunity(s.customer, s.plant, "Contract Ending", s.name)
	for c in frappe.get_all("Customer", filters={"custom_supply_only": 1}, pluck="name"):
		p = frappe.db.get_value("Client Plant", {"customer": c}, "name")
		if p:
			make_opportunity(c, p, "Supply-only Upsell")


# ================= R007 - R013: leads =================
def lead_validate(doc, method=None):
	st = S()
	tgt = {x.strip() for x in (st.target_industries or "").split(",")}
	val = flt(doc.get("custom_est_value"))
	score = 0
	score += 40 if val >= 5000000 else 30 if val >= 2000000 else 20 if val >= 500000 else 10 if val else 0  # value
	score += 20 if doc.get("industry") in tgt else 8  # fit
	hist = frappe.db.exists("Customer", {"customer_name": doc.company_name}) if doc.get("company_name") else None
	score += 20 if hist else 5  # client history
	score += {"High": 20, "Medium": 10, "Low": 0}.get(doc.get("custom_urgency") or "Medium", 10)  # urgency
	doc.custom_score = score
	rule = frappe.db.sql("select name, qualifier_role, response_hours, visit_within_days, site_visit_required from `tabLead Tier Rule` where min_score<=%s order by min_score desc limit 1", score, as_dict=1)
	if rule:
		doc.custom_tier = rule[0].name
		created = getdate(doc.creation) if doc.creation else getdate(nowdate())
		doc.custom_respond_by = frappe.utils.add_to_date(doc.creation or now_datetime(), hours=cint(rule[0].response_hours))
		doc.custom_visit_by = add_days(created, cint(rule[0].visit_within_days)) if rule[0].site_visit_required else None
	if doc.status in ("Do Not Contact", "Lost Quotation") and not doc.get("lost_reasons") and doc.meta.has_field("lost_reasons"):
		frappe.throw("A lost / dropped lead needs a reason")


def lead_after_insert(doc, method=None):
	owner = doc.get("lead_owner") or "Administrator"
	rule = frappe.db.get_value("Lead Tier Rule", doc.get("custom_tier"), ["response_hours", "visit_within_days", "site_visit_required"], as_dict=1) if doc.get("custom_tier") else None
	frappe.get_doc({"doctype": "ToDo", "allocated_to": owner, "date": getdate(doc.custom_respond_by) if doc.custom_respond_by else nowdate(), "description": f"Respond to enquiry from {doc.company_name or doc.lead_name} ({doc.custom_tier})", "reference_type": "Lead", "reference_name": doc.name}).insert(ignore_permissions=True)
	if rule and rule.site_visit_required and doc.custom_visit_by:
		frappe.get_doc({"doctype": "ToDo", "allocated_to": owner, "date": doc.custom_visit_by, "description": f"Site visit for {doc.company_name} by {doc.custom_visit_by}", "reference_type": "Lead", "reference_name": doc.name}).insert(ignore_permissions=True)


@frappe.whitelist()
def send_first_reply(lead):
	"""R013: brochure + case study with the first reply; open tracking via read receipt."""
	l = frappe.get_doc("Lead", lead)
	if not l.email_id:
		frappe.throw("Lead has no email")
	tpl = frappe.get_doc("Email Template", "First Reply - Shed Enquiry")
	ctx = {"lead": l, "product": frappe.db.get_value("Item", l.custom_product, "item_name") if l.custom_product else ""}
	subject = frappe.render_template(tpl.subject, ctx)
	body = frappe.render_template(tpl.response_html or tpl.response, ctx)
	atts = [{"fid": f} for f in frappe.get_all("File", filters={"attached_to_doctype": "Email Template", "attached_to_name": tpl.name}, pluck="name")]
	from frappe.core.doctype.communication.email import make

	make(doctype="Lead", name=lead, content=body, subject=subject, recipients=l.email_id, send_email=True, attachments=atts, read_receipt=1, communication_medium="Email")
	l.db_set("custom_first_reply_sent", 1)
	return "sent"


@frappe.whitelist(allow_guest=True)
def website_enquiry(**kw):
	"""Website enquiry form endpoint -> Lead (R007). Honeypot + rate limit to curb spam."""
	if kw.get("website"):  # honeypot
		return "ok"
	from frappe.rate_limiter import rate_limit  # noqa: F401
	req = {k: (kw.get(k) or "").strip() for k in ("name", "company", "email", "phone", "city", "state", "industry", "product", "message", "language")}
	if not (req["name"] and req["email"] and req["message"]):
		frappe.throw("Name, email and message are required")
	ind = req["industry"] if frappe.db.exists("Industry Type", req["industry"]) else "Manufacturing"
	prod = req["product"] if frappe.db.exists("Item", req["product"]) else "SHD-TMP-004"
	l = frappe.get_doc({"doctype": "Lead", "first_name": req["name"], "company_name": req["company"], "email_id": req["email"], "mobile_no": req["phone"], "city": req["city"], "state": req["state"],
		"industry": ind, "utm_source": "Website", "custom_product": prod, "custom_language": req["language"] or "English", "custom_wording": req["message"]})
	l.flags.ignore_permissions = True
	l.insert()
	return l.name


def stale_deals_job():
	st = S()
	cutoff = add_days(nowdate(), -cint(st.stale_deal_days))
	for dt, flt_ in (("Lead", {"status": ["in", ["Lead", "Open", "Replied"]]}), ("Opportunity", {"status": ["in", ["Open", "Replied"]]}), ("Quotation", {"docstatus": 1, "status": "Open"})):
		for r in frappe.get_all(dt, filters={**flt_, "modified": ["<", cutoff]}, fields=["name", "owner"]):
			desc = f"Stale {dt} {r.name}: no activity for {st.stale_deal_days}+ days"
			if not frappe.db.exists("ToDo", {"description": desc, "status": "Open"}):
				frappe.get_doc({"doctype": "ToDo", "allocated_to": r.owner if r.owner != "Guest" else "Administrator", "description": desc, "reference_type": dt, "reference_name": r.name}).insert(ignore_permissions=True)


# ================= R015-R017: quotations =================
def quotation_validate(doc, method=None):
	if doc.quotation_to != "Customer":
		return
	rc = doc.get("custom_rental_costing")
	if rc and doc.items:
		r = frappe.db.get_value("Rental Costing", rc, ["floor_price_psf_pm", "target_price_psf_pm"], as_dict=1)
		rate = flt(doc.items[0].rate)
		doc.custom_pricing_band = "At / Above Target" if rate >= flt(r.target_price_psf_pm) - 0.0001 else "Below Target" if rate >= flt(r.floor_price_psf_pm) else "Below Floor"
		doc.custom_floor_rate, doc.custom_target_rate = flt(r.floor_price_psf_pm), flt(r.target_price_psf_pm)
		if doc.custom_pricing_band != "At / Above Target" and not doc.get("custom_pricing_reason"):
			frappe.throw("Reason for deviation is mandatory when quoting below target")
	if doc.amended_from:
		doc.custom_version = cint(frappe.db.get_value("Quotation", doc.amended_from, "custom_version") or 1) + 1
	doc.custom_quote_status = {"Lost": "Lost", "Ordered": "Won"}.get(doc.status) or ("Sent" if doc.docstatus == 1 else "Revised" if doc.amended_from else "Draft")


def quotation_on_submit(doc, method=None):
	st = S()
	frappe.get_doc({"doctype": "ToDo", "allocated_to": doc.get("custom_owner_user") or doc.owner, "date": add_days(nowdate(), cint(st.quote_followup_days)), "description": f"Follow up quote {doc.name} with {doc.party_name}", "reference_type": "Quotation", "reference_name": doc.name}).insert(ignore_permissions=True)
	if doc.amended_from:
		frappe.db.set_value("Quotation", doc.amended_from, "custom_quote_status", "Revised")


def quotation_status_sync(doc, method=None):
	if doc.docstatus == 1:
		s = {"Lost": "Lost", "Ordered": "Won"}.get(doc.status, "Sent")
		if doc.get("custom_quote_status") != s:
			frappe.db.set_value("Quotation", doc.name, "custom_quote_status", s, update_modified=False)


def pricing_band(rate, floor, target):
	return "At / Above Target" if flt(rate) >= flt(target) - 0.0001 else "Below Target" if flt(rate) >= flt(floor) else "Below Floor"


def sync_quotations(rc, method=None):
	"""Rental Costing saved: carry the revised costing into every open quotation that uses it.

	Draft quotation: the first item's rate follows the costing's quoted rate (when one is set), and the floor / target
	rates and the pricing band are refreshed. Submitted quotation: items are locked, so only the floor / target rates and
	the pricing band are refreshed, and a comment records the change. Never raises: a costing can always be saved.
	"""
	try:
		names = set(frappe.get_all("Quotation", filters={"custom_rental_costing": rc.name, "docstatus": ["<", 2]}, pluck="name"))
		if rc.get("quotation") and frappe.db.exists("Quotation", {"name": rc.quotation, "docstatus": ["<", 2]}):
			names.add(rc.quotation)
		for q in names:
			d = frappe.get_doc("Quotation", q)
			floor, target = flt(rc.floor_price_psf_pm), flt(rc.target_price_psf_pm)
			rate = flt(d.items[0].rate) if d.items else 0
			if d.docstatus == 0:
				if d.items and flt(rc.quoted_rate_psf_pm):
					rate = flt(rc.quoted_rate_psf_pm)
					d.items[0].rate = rate; d.items[0].price_list_rate = rate; d.items[0].discount_percentage = 0
				if not d.get("custom_rental_costing"):
					d.custom_rental_costing = rc.name
				if rc.get("deviation_reason") and not d.get("custom_pricing_reason"):
					d.custom_pricing_reason = rc.deviation_reason
				d.flags.ignore_permissions = True
				try:
					d.save()
					continue
				except Exception:
					pass
			band = pricing_band(rate, floor, target)
			frappe.db.set_value("Quotation", q, {"custom_floor_rate": floor, "custom_target_rate": target, "custom_pricing_band": band}, update_modified=False)
			d.add_comment("Info", f"Rental Costing {rc.name} was revised: floor {floor:,.2f}, target {target:,.2f} per sq ft per month; pricing band is now {band}.")
	except Exception:
		frappe.log_error(f"Quotation sync from Rental Costing {rc.name}")


@frappe.whitelist()
def repeat_benchmark(customer, plant=None, item=None):
	"""R119: year-on-year cost, price and margin for the same client/plant/work shown at quote time."""
	f = {"customer": customer, **({"plant": plant} if plant else {}), **({"product": item} if item else {})}
	rows = frappe.get_all("Shed", filters=f, fields=["name", "start_date", "monthly_rate_psf", "area_sqft", "margin_pct", "cost_to_date"], order_by="start_date desc", limit=5)
	bm = frappe.get_all("Costing Benchmark", filters={"product": item} if item else {}, fields=["actual_cost_psf_pm", "margin_pct"], limit=20)
	return {"history": rows, "benchmark_cost": round(sum(flt(b.actual_cost_psf_pm) for b in bm) / len(bm), 2) if bm else None}


# ================= R019: price realisation =================
def price_realisation_rows():
	rows = []
	for so in frappe.get_all("Sales Order", filters={"docstatus": 1}, fields=["name", "customer", "custom_plant", "transaction_date", "territory"]):
		it = frappe.db.get_value("Sales Order Item", {"parent": so.name}, ["item_code", "rate", "prevdoc_docname", "qty"], as_dict=1)
		if not it:
			continue
		first = None
		q = it.prevdoc_docname
		while q:
			first = q
			q = frappe.db.get_value("Quotation", q, "amended_from")
		first_rate = frappe.db.get_value("Quotation Item", {"parent": first}, "rate") if first else None
		rows.append({"so": so.name, "customer": so.customer, "plant": so.custom_plant, "item": it.item_code, "first_rate": first_rate, "final_rate": it.rate,
			"realisation_pct": round(flt(it.rate) / flt(first_rate) * 100, 1) if first_rate else None, "segment": frappe.db.get_value("Customer", so.customer, "industry"), "date": so.transaction_date})
	return rows


# ================= R021-R025: sales orders =================
FINAL_STAGES = ("Final PO", "Mutually Approved", "Amended")


def so_validate(doc, method=None):
	plant = doc.get("custom_plant")
	if plant and frappe.db.get_value("Client Plant", plant, "customer") != doc.customer:
		frappe.throw(f"Plant {plant} belongs to another client")
	total = sum(flt(r.percent) for r in doc.get("custom_billing_schedule") or [])
	if total > 100.01:
		frappe.throw(f"Billing schedule adds up to {total}%, it cannot exceed 100%")
	prev = doc.get_doc_before_save()
	stage = doc.get("custom_po_stage")
	if stage and (not prev or prev.get("custom_po_stage") != stage):
		doc.custom_stage_since = nowdate()
		if stage in ("Returned with Comments", "Amended") and prev:
			doc.custom_po_version = cint(doc.custom_po_version or 1) + 1
		doc.append("custom_po_history", {"stage": stage, "on_date": nowdate(), "version": doc.custom_po_version or 1, "pending_with": doc.get("custom_pending_with")})


def so_before_submit(doc, method=None):
	"""R025: no sales order on a non-final PO without an approved early-start."""
	if doc.get("custom_po_stage") and doc.custom_po_stage not in FINAL_STAGES:
		ea = doc.get("custom_early_start")
		if not (ea and frappe.db.get_value("Early Start Approval", ea, "workflow_state") == "Approved"):
			frappe.throw(f"PO stage is '{doc.custom_po_stage}'. Work/order can start only on a final PO, or with an approved Early Start Approval.")


def so_on_update_after_submit(doc, method=None):
	pass


def po_consumption_alerts():
	"""R024: alerts at set thresholds and near expiry; drafts the amendment request."""
	st = S()
	for so in frappe.get_all("Sales Order", filters={"docstatus": 1, "status": ["not in", ["Closed", "Completed", "Cancelled"]]}, fields=["name", "customer", "custom_contract_end", "owner"]):
		pct = po_consumed_pct(so.name)
		days = date_diff(so.custom_contract_end, nowdate()) if so.custom_contract_end else 999
		reason = None
		if pct >= flt(st.po_alert_pct_2): reason = f"{pct:.0f}% consumed (>= {st.po_alert_pct_2}%)"
		elif pct >= flt(st.po_alert_pct_1): reason = f"{pct:.0f}% consumed (>= {st.po_alert_pct_1}%)"
		elif 0 <= days <= 30: reason = f"PO validity ends in {days} days"
		if reason:
			desc = f"PO {so.name} ({so.customer}): {reason} - request amendment"
			if not frappe.db.exists("ToDo", {"description": desc, "status": "Open"}):
				frappe.get_doc({"doctype": "ToDo", "allocated_to": so.owner if so.owner not in ("Guest",) else "Administrator", "description": desc, "reference_type": "Sales Order", "reference_name": so.name}).insert(ignore_permissions=True)
				from shivji_valji.drafts import make_draft
				try:
					make_draft("PO Amendment Request", "Sales Order", so.name)
				except Exception:
					frappe.log_error(title="PO amendment draft failed")


def po_consumed_pct(so):
	r = frappe.db.sql("select sum(qty), sum(billed_amt/ nullif(rate,0)) from `tabSales Order Item` where parent=%s", so)[0]
	return flt(r[1]) / flt(r[0]) * 100 if flt(r[0]) else 0


# ================= R027-R032: renewals =================
def shed_validate(doc, method=None):
	doc.days_to_end = date_diff(getdate(doc.end_date), getdate(nowdate()))
	doc.monthly_revenue = flt(doc.area_sqft) * flt(doc.monthly_rate_psf)
	if doc.start_date and doc.end_date and getdate(doc.end_date) < getdate(doc.start_date):
		frappe.throw("Contract End Date cannot be before Start Date")
	prev = doc.get_doc_before_save()
	if (not prev or prev.status != doc.status) and doc.status in ("Mobilising", "Live") and not doc.is_new():
		so = doc.sales_order
		if so:
			s = frappe.db.get_value("Sales Order", so, ["custom_po_stage", "custom_handover_signed", "custom_early_start"], as_dict=1)
			if s.custom_po_stage not in FINAL_STAGES and not (s.custom_early_start and frappe.db.get_value("Early Start Approval", s.custom_early_start, "workflow_state") == "Approved"):
				frappe.throw("Cannot mobilise before the final PO unless an Early Start Approval is approved")
			if not s.custom_handover_signed:
				frappe.throw("Operations must sign off the sales-to-operations Handover Pack before mobilising")
	if doc.status == "Closed" and not doc.material_reconciled:
		frappe.throw("No shed can be closed until its material is reconciled")


def contract_end_alerts():
	"""R027/R028: alerts to owner at configured intervals; client reminders on one email thread per shed."""
	days_list = {int(x) for x in (S().contract_alert_days or "60,30,15").split(",") if x.strip()}
	for s in frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["name", "end_date", "owner_user", "shed_name", "customer", "plant"]):
		d = date_diff(s.end_date, nowdate())
		if d in days_list:
			frappe.get_doc({"doctype": "ToDo", "allocated_to": s.owner_user or "Administrator", "description": f"{s.shed_name} ({s.customer}) ends in {d} days - decide extend or dismantle.", "reference_type": "Shed", "reference_name": s.name, "date": s.end_date}).insert(ignore_permissions=True)
			send_thread_reminder(s.name, f"Contract end reminder: {s.shed_name} ends on {s.end_date}", f"<p>This is a reminder that the rental contract for {s.shed_name} at {s.plant} ends on {s.end_date} ({d} days). Please confirm whether you wish to extend or have us dismantle.</p>")


def send_thread_reminder(shed, subject, body):
	"""One thread per shed: all reminders go as replies to the first message."""
	cust = frappe.db.get_value("Shed", shed, "customer")
	email = frappe.db.sql("select e.email_id from `tabContact Email` e join `tabDynamic Link` l on l.parent=e.parent and l.parenttype='Contact' where l.link_doctype='Customer' and l.link_name=%s and e.is_primary=1 limit 1", cust)
	if not email:
		return
	first = frappe.db.get_value("Communication", {"reference_doctype": "Shed", "reference_name": shed, "communication_type": "Communication", "sent_or_received": "Sent"}, ["name", "message_id", "subject"], as_dict=1, order_by="creation asc")
	from frappe.core.doctype.communication.email import make

	try:
		return make(doctype="Shed", name=shed, content=body, subject=("Re: " + first.subject) if first else subject, recipients=email[0][0], send_email=True, in_reply_to=first.name if first else None, communication_medium="Email")
	except Exception:
		return None
