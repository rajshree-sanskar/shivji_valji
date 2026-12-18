"""Billing: milestone triggers, draft invoices, billing assurance (R033-R042), revenue treatment (R043-R044)."""
import frappe
from frappe.utils import add_days, date_diff, flt, getdate, nowdate


def settings():
	return frappe.get_cached_doc("Shivji Valji Settings")


# ---------- R033 / R035: triggers and draft invoices ----------
def fire_milestone_event(so, milestone, ref_doctype, ref_name):
	"""Mark an event-triggered milestone as occurred and raise the draft invoice."""
	rows = frappe.get_all("Billing Milestone", filters={"parent": so, "parenttype": "Sales Order", "milestone": milestone, "trigger_type": "Event", "event_done": 0, "invoiced": 0}, pluck="name")
	for r in rows:
		frappe.db.set_value("Billing Milestone", r, {"event_done": 1, "event_ref": f"{ref_doctype}: {ref_name}"})
	if rows:
		generate_due_invoices(so_name=so)


def generate_due_invoices(so_name=None):
	"""Daily job + on-event: create draft invoices (or proformas for advances) for milestones that are due."""
	today = getdate(nowdate())
	filters = {"parenttype": "Sales Order", "invoiced": 0, "status": ["in", ["Pending", None, ""]]}
	if so_name:
		filters["parent"] = so_name
	made = []
	for m in frappe.get_all("Billing Milestone", filters=filters, fields=["name", "parent", "milestone", "trigger_type", "due_date", "event_done", "percent", "amount", "period_from", "period_to"]):
		if frappe.db.get_value("Sales Order", m.parent, "docstatus") != 1 or frappe.db.get_value("Sales Order", m.parent, "status") in ("Closed", "Cancelled"):
			continue
		due = (m.trigger_type == "Date" and m.due_date and getdate(m.due_date) <= today) or (m.trigger_type == "Event" and m.event_done)
		if not due:
			continue
		try:
			made.append(create_milestone_document(m))
		except Exception:
			frappe.log_error(title=f"Milestone billing failed {m.parent}/{m.milestone}")
	return made


def create_milestone_document(m):
	so = frappe.get_doc("Sales Order", m.parent)
	if m.milestone == "Advance":
		return create_proforma(so, m)
	from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice

	si = make_sales_invoice(so.name)
	si.custom_plant = so.get("custom_plant")
	shed = frappe.db.get_value("Shed", {"sales_order": so.name}, ["name", "area_sqft", "end_date"], as_dict=1)
	si.custom_shed = shed.name if shed else None
	si.custom_milestone_row = m.name
	si.custom_owner_user = so.get("custom_owner_user")
	si.set_posting_time = 0
	pct = flt(m.percent) / 100
	si.custom_charge_type = "Rent" if m.milestone in ("Monthly Instalment", "Monthly Area-based") else "Mob/Demob" if m.milestone == "Mob/Demob" else "One-time Charge"
	evidence = []
	if m.milestone == "Monthly Area-based":
		jm = frappe.db.get_value("Joint Measurement", {"shed": si.custom_shed, "docstatus": 1, "invoiced": 0}, ["name", "measured_area", "period_from", "period_to", "photos"], as_dict=1, order_by="period_to asc")
		if not jm:
			frappe.db.set_value("Billing Milestone", m.name, "evidence", "Waiting for signed joint measurement")
			return None
		for it in si.items:
			it.qty = jm.measured_area
		si.custom_bill_from, si.custom_bill_to, si.custom_joint_measurement = jm.period_from, jm.period_to, jm.name
		evidence.append(("Joint Measurement", jm.name))
	else:
		for it in si.items:
			it.qty = flt(it.qty) * (pct or 1)  # rate remains the PO rate (R036)
		start = so.get("custom_contract_start") or nowdate()
		if si.custom_charge_type == "Rent":
			si.custom_bill_from = m.get("period_from") or m.due_date or start
			si.custom_bill_to = m.get("period_to") or add_days(frappe.utils.add_months(si.custom_bill_from, 1), -1)
			si.posting_date = si.custom_bill_from; si.set_posting_time = 1  # advance billing for the period
			si.payment_terms_template = None; si.set("payment_schedule", [])
			si.due_date = add_days(si.posting_date, 30)
	for d in frappe.get_all("Site Document", filters={"shed": si.custom_shed, "status": ["in", ["Signed", "Filed"]]}, pluck="name"):
		evidence.append(("Site Document", d))
	si.remarks = f"Auto-generated from billing milestone '{m.milestone}' of {so.name}. Evidence: " + ", ".join(f"{a} {b}" for a, b in evidence)
	si.flags.ignore_mandatory = True
	si.insert(ignore_permissions=True)
	for dtp, dn in evidence:
		for f in frappe.get_all("File", filters={"attached_to_doctype": dtp, "attached_to_name": dn}, fields=["file_url", "file_name"]):
			frappe.get_doc({"doctype": "File", "file_url": f.file_url, "file_name": f.file_name, "attached_to_doctype": "Sales Invoice", "attached_to_name": si.name}).insert(ignore_permissions=True)
	frappe.db.set_value("Billing Milestone", m.name, {"status": "Draft Invoice Created", "invoiced": 1, "sales_invoice": si.name, "evidence": "; ".join(f"{a} {b}" for a, b in evidence)})
	frappe.get_doc({"doctype": "ToDo", "allocated_to": si.get("custom_owner_user") or "Administrator", "description": f"Review draft invoice {si.name} ({m.milestone}) and post.", "reference_type": "Sales Invoice", "reference_name": si.name}).insert(ignore_permissions=True)
	return si.name


def create_proforma(so, m):
	"""Proforma for advance: print format 'Proforma Invoice' on the Sales Order; the client pays against the SO and the receipt marks the milestone Paid."""
	from erpnext.accounts.doctype.payment_request.payment_request import make_payment_request

	ref = f"Proforma for {so.name} - Advance {flt(m.percent)}% = {frappe.utils.fmt_money(m.amount)}"
	frappe.db.set_value("Billing Milestone", m.name, {"status": "Proforma Raised", "proforma_ref": ref})
	frappe.get_doc({"doctype": "ToDo", "allocated_to": so.get("custom_owner_user") or "Administrator", "description": f"Send proforma (print format 'Proforma Invoice') for advance on {so.name}: {frappe.utils.fmt_money(m.amount)}", "reference_type": "Sales Order", "reference_name": so.name}).insert(ignore_permissions=True)
	return ref


def advance_received(doc, method=None):
	"""Payment Entry against an SO -> mark advance milestone paid and continue the workflow (R113)."""
	for r in doc.references:
		if r.reference_doctype == "Sales Order":
			for m in frappe.get_all("Billing Milestone", filters={"parent": r.reference_name, "milestone": "Advance", "status": ["in", ["Pending", "Proforma Raised"]]}, pluck="name"):
				frappe.db.set_value("Billing Milestone", m, {"status": "Paid", "invoiced": 1})
				from shivji_valji.events import after_advance_received
				after_advance_received(r.reference_name, doc.name)


# ---------- R036-R040: billing assurance ----------
def si_validate(doc, method=None):
	if doc.is_return:
		if not doc.get("custom_credit_reason"):
			frappe.throw("Credit note reason is mandatory")
		return
	st = settings()
	so_names = {i.sales_order for i in doc.items if i.sales_order}
	apply_revenue_treatment(doc)
	if not so_names:
		return
	# party / entity / plant
	plant = doc.get("custom_plant")
	so_plants = {frappe.db.get_value("Sales Order", s, "custom_plant") for s in so_names}
	if not plant:
		doc.custom_plant = plant = next(iter(so_plants))
	if plant not in so_plants:
		frappe.throw(f"Plant {plant} on the invoice differs from the PO plant {', '.join(map(str, so_plants))}")
	if frappe.db.get_value("Client Plant", plant, "customer") != doc.customer:
		frappe.throw("Plant does not belong to the billed client")
	for s in so_names:
		so = frappe.db.get_value("Sales Order", s, ["company", "customer"], as_dict=1)
		if so.company != doc.company:
			frappe.throw(f"Billing entity {doc.company} differs from PO entity {so.company}")
		if so.customer != doc.customer:
			frappe.throw("Invoice client differs from PO client")
	# GST rate check
	allowed = {flt(x) for x in (st.allowed_gst_rates or "18").split(",") if x.strip()}
	rate = sum(flt(t.rate) for t in doc.taxes if t.get("gst_tax_type") in ("cgst", "sgst", "igst"))
	if doc.taxes and any(t.get("gst_tax_type") for t in doc.taxes) and rate not in allowed:
		frappe.throw(f"GST rate {rate}% is not in the allowed list {sorted(allowed)}")
	# R036 rate lock
	if st.lock_billing_rate:
		for it in doc.items:
			if it.so_detail:
				po_rate = frappe.db.get_value("Sales Order Item", it.so_detail, "rate")
				if abs(flt(it.rate) - flt(po_rate)) > 0.005:
					frappe.throw(f"Row {it.idx}: rate {it.rate} differs from PO rate {po_rate}. The rate comes from the PO and cannot be typed.")
	# R038 completeness: every line must be in PO scope
	for it in doc.items:
		if not it.so_detail:
			frappe.throw(f"Row {it.idx}: '{it.item_code}' is not a line on the PO. Only PO-scope items (incl. mob/demob, extra area, billable repair, transport) may be billed.")
	check_period_and_area(doc)
	flags = frappe.get_all("Billing Flag", filters={"sales_order": ["in", list(so_names)], "status": "Open"}, fields=["name", "flag_type", "estimated_amount"])
	if flags and doc.docstatus == 0:
		frappe.msgprint("Open billing flags exist for this PO (extra work / repairs / transport not yet billed):<br>" + "<br>".join(f"{f.name}: {f.flag_type} ~ {f.estimated_amount}" for f in flags), indicator="orange", title="Billing completeness")


def check_period_and_area(doc):
	"""R037: periods checked for gaps/overlaps; billed area vs joint measurement."""
	if doc.get("custom_charge_type") != "Rent" or not doc.get("custom_shed"):
		return
	if not (doc.custom_bill_from and doc.custom_bill_to):
		frappe.throw("Billing period From/To is required for rent invoices")
	if getdate(doc.custom_bill_to) < getdate(doc.custom_bill_from):
		frappe.throw("Billing period To is before From")
	prev = frappe.get_all("Sales Invoice", filters={"custom_shed": doc.custom_shed, "custom_charge_type": "Rent", "docstatus": ["<", 2], "is_return": 0, "name": ["!=", doc.name or ""]},
		fields=["name", "custom_bill_from", "custom_bill_to"], order_by="custom_bill_to asc")
	last_end = None
	for p in prev:
		if p.custom_bill_from and p.custom_bill_to:
			if getdate(p.custom_bill_from) <= getdate(doc.custom_bill_to) and getdate(p.custom_bill_to) >= getdate(doc.custom_bill_from):
				frappe.throw(f"Billing period overlaps invoice {p.name} ({p.custom_bill_from} to {p.custom_bill_to})")
			if getdate(p.custom_bill_to) < getdate(doc.custom_bill_from):
				last_end = getdate(p.custom_bill_to) if not last_end or getdate(p.custom_bill_to) > last_end else last_end
	if last_end and date_diff(doc.custom_bill_from, last_end) > 1:
		frappe.msgprint(f"Gap of {date_diff(doc.custom_bill_from, last_end) - 1} day(s) since previous invoice period ended {last_end}", indicator="orange", title="Billing period gap")
	if doc.get("custom_joint_measurement"):
		jm = frappe.db.get_value("Joint Measurement", doc.custom_joint_measurement, ["measured_area", "docstatus", "shed"], as_dict=1)
		if jm.docstatus != 1:
			frappe.throw("Joint measurement is not signed/submitted")
		if jm.shed != doc.custom_shed:
			frappe.throw("Joint measurement belongs to a different shed")
		for it in doc.items:
			if flt(it.qty) > flt(jm.measured_area) + 0.01:
				frappe.throw(f"Row {it.idx}: billed area {it.qty} exceeds measured area {jm.measured_area}")


def si_before_submit(doc, method=None):
	st = settings()
	if st.maker_checker and frappe.session.user not in ("Administrator",) and doc.owner == frappe.session.user and not doc.is_return:
		frappe.throw("Maker-checker: the person who prepared this invoice cannot post it. Ask a Billing Checker to submit.")
	if st.maker_checker and frappe.session.user != "Administrator" and "Billing Checker" not in frappe.get_roles() and "Accounts Manager" not in frappe.get_roles():
		frappe.throw("Only a Billing Checker / Accounts Manager can post invoices")


def si_on_submit(doc, method=None):
	if doc.get("custom_joint_measurement"):
		frappe.db.set_value("Joint Measurement", doc.custom_joint_measurement, {"invoiced": 1, "sales_invoice": doc.name})
	m = doc.get("custom_milestone_row")
	if m and frappe.db.exists("Billing Milestone", m):
		frappe.db.set_value("Billing Milestone", m, "status", "Invoiced")
	for f in frappe.get_all("Billing Flag", filters={"sales_order": ["in", list({i.sales_order for i in doc.items if i.sales_order})], "status": "Open"}, pluck="name"):
		if any((i.item_code or "") for i in doc.items) and doc.get("custom_charge_type") in ("Mob/Demob", "Transport", "Repair", "One-time Charge"):
			frappe.db.set_value("Billing Flag", f, {"status": "Billed", "sales_invoice": doc.name})


# ---------- R043/R044: revenue treatment ----------
def apply_revenue_treatment(doc):
	ct = doc.get("custom_charge_type")
	if not ct:
		return
	rule = frappe.db.get_value("Revenue Treatment Rule", ct, "treatment")
	acct = frappe.db.get_value("Account", {"account_name": "Deferred Revenue", "company": doc.company}, "name")
	if not rule or not acct:
		return
	start, end = doc.get("custom_bill_from"), doc.get("custom_bill_to")
	if rule == "Defer over contract period":
		so = next((i.sales_order for i in doc.items if i.sales_order), None)
		if so:
			start, end = frappe.db.get_value("Sales Order", so, ["custom_contract_start", "custom_contract_end"])
	for it in doc.items:
		if rule == "Recognise on invoice" or not (start and end) or getdate(end) <= getdate(start):
			it.enable_deferred_revenue = 0
		else:
			it.enable_deferred_revenue = 1
			it.service_start_date, it.service_end_date, it.deferred_revenue_account = start, end, acct


@frappe.whitelist()
def raise_billing_flag_from_repair(doc, method=None):
	"""R038: billable repair logged on a shed raises a billing flag."""
	for r in doc.repairs:
		if r.billable and not frappe.db.exists("Billing Flag", {"source_doctype": "Shed Repair", "source_name": r.name}):
			if not r.name:
				continue
			frappe.get_doc({"doctype": "Billing Flag", "shed": doc.name, "sales_order": doc.sales_order, "flag_type": "Billable Repair", "estimated_amount": flt(r.labour_cost) + flt(r.material_cost),
				"description": r.cause, "source_doctype": "Shed Repair", "source_name": r.name}).insert(ignore_permissions=True)


# ---------- contract scheduling: billing schedule from payment terms ----------
def month_periods(start, end, calendar=True):
	"""Split start..end into monthly periods. Calendar months give a short first/last period (pro-rated by days)."""
	from frappe.utils import add_months, get_last_day
	start, end = getdate(start), getdate(end)
	out, cur = [], start
	while cur <= end:
		stop = get_last_day(cur) if calendar else add_days(add_months(cur, 1), -1)
		stop = min(getdate(stop), end)
		out.append((cur, stop))
		cur = add_days(stop, 1)
	return out


def build_schedule(doc):
	"""Billing schedule rows for a Sales Order from its payment terms template.
	One-time terms become a single milestone; a term marked recurring is spread over the contract
	in monthly instalments, each instalment weighted by the days it covers."""
	tpl = doc.get("payment_terms_template")
	start, end = doc.get("custom_contract_start"), doc.get("custom_contract_end")
	if not tpl or not start or not end:
		frappe.throw("Set the payment terms template, contract start and contract end first.")
	base = flt(doc.get("net_total") or doc.get("total"))
	rows = []
	for t in frappe.get_doc("Payment Terms Template", tpl).terms:
		portion = flt(t.invoice_portion)
		if t.get("custom_recurring"):
			periods = month_periods(start, end, calendar=(t.get("custom_recurring_basis") or "Calendar month") == "Calendar month")
			days = sum(date_diff(b, a) + 1 for a, b in periods)
			for a, b in periods:
				w = (date_diff(b, a) + 1) / days
				rows.append({"milestone": "Monthly Instalment", "trigger_type": "Date", "due_date": a, "period_from": a, "period_to": b,
					"percent": round(portion * w, 4), "amount": round(base * portion / 100 * w, 2), "status": "Pending"})
		else:
			ms = t.get("custom_milestone") or "Advance"
			trig = t.get("custom_trigger") or ("Date" if ms == "Advance" else "Event")
			due = (doc.get("transaction_date") if ms == "Advance" else end if ms == "Completion" else None) if trig == "Date" else None
			rows.append({"milestone": ms, "trigger_type": trig, "due_date": due, "percent": portion, "amount": round(base * portion / 100, 2), "status": "Pending"})
	return rows


def auto_schedule(doc, method=None):
	"""Sales Order validate: build the schedule once, when terms and contract dates are known and nothing is scheduled yet."""
	if doc.get("payment_terms_template") and doc.get("custom_contract_start") and doc.get("custom_contract_end") and not doc.get("custom_billing_schedule"):
		if frappe.db.exists("Payment Terms Template Detail", {"parent": doc.payment_terms_template, "custom_recurring": 1}):
			doc.set("custom_billing_schedule", build_schedule(doc))


@frappe.whitelist()
def generate_schedule(sales_order):
	doc = frappe.get_doc("Sales Order", sales_order)
	doc.check_permission("write")
	if any(r.invoiced for r in doc.get("custom_billing_schedule") or []):
		frappe.throw("Some milestones are already invoiced; the schedule can no longer be regenerated.")
	rows = build_schedule(doc)
	if doc.docstatus == 0:
		doc.set("custom_billing_schedule", rows)
		doc.save()
	else:
		frappe.db.delete("Billing Milestone", {"parent": doc.name, "parenttype": "Sales Order"})
		for i, r in enumerate(rows, 1):
			frappe.get_doc({"doctype": "Billing Milestone", "parent": doc.name, "parenttype": "Sales Order", "parentfield": "custom_billing_schedule", "idx": i, **r}).db_insert()
	return len(rows)
