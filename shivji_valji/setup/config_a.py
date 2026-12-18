"""System configuration mapped to ERPNext standard features (run once; idempotent)."""
import traceback

import frappe

CO = "Shivji Valji Sheds Pvt. Ltd."
AB = "SVS"
RESULTS = []


def step(fn):
	def w(*a, **k):
		try:
			fn(*a, **k)
			frappe.db.commit()
			RESULTS.append((fn.__name__, "ok"))
		except Exception:
			frappe.db.rollback()
			RESULTS.append((fn.__name__, traceback.format_exc().splitlines()[-1]))
			print("FAILED", fn.__name__, traceback.format_exc()[-600:])
	return w


def acct(name, parent, root=None, account_type=None, cost_category=None):
	full = f"{name} - {AB}"
	if frappe.db.exists("Account", full):
		d = frappe.get_doc("Account", full)
	else:
		d = frappe.get_doc({"doctype": "Account", "account_name": name, "parent_account": f"{parent} - {AB}", "company": CO, "is_group": 0, "account_type": account_type or ""})
		d.insert(ignore_permissions=True)
	if cost_category:
		frappe.db.set_value("Account", full, "custom_cost_category", cost_category)
	return full


@step
def settings_and_rules():
	s = frappe.get_doc("Shivji Valji Settings")
	s.save()
	rules = [("Tier 1 - Site visit in 2 days", 70, "Sales Manager", 4, 1, 2, "Deep"), ("Tier 2 - Site visit in 7 days", 45, "Sales User", 24, 1, 7, "Standard"), ("Tier 3 - Remote qualification", 0, "Sales User", 48, 0, 0, "Light")]
	for t, m, r, h, sv, vd, dp in rules:
		if not frappe.db.exists("Lead Tier Rule", t):
			frappe.get_doc({"doctype": "Lead Tier Rule", "tier": t, "min_score": m, "qualifier_role": r, "response_hours": h, "site_visit_required": sv, "visit_within_days": vd, "depth": dp}).insert()
	for c, t, kw in [("Rent", "Defer over service period", "shed"), ("Mob/Demob", "Defer over contract period", "mob"), ("One-time Charge", "Recognise on invoice", ""), ("Advance", "Defer over contract period", ""), ("Transport", "Recognise on invoice", "transport"), ("Repair", "Recognise on invoice", "repair")]:
		if not frappe.db.exists("Revenue Treatment Rule", c):
			frappe.get_doc({"doctype": "Revenue Treatment Rule", "charge_type": c, "treatment": t, "item_keyword": kw}).insert()


@step
def accounts_and_deferral():
	acct("Deferred Revenue", "Current Liabilities", account_type="")
	acct("Unbilled Revenue", "Current Assets")
	acct("Rental Income", "Direct Income")
	acct("TDS Receivable", "Current Assets")
	acct("Site Labour Cost", "Direct Expenses", cost_category="Labour")
	acct("Labour Cost Absorbed", "Direct Expenses", cost_category="Labour")
	acct("Site Consumables", "Direct Expenses", cost_category="Material")
	acct("Site Overheads", "Direct Expenses", cost_category="Expense")
	acct("Equipment Hire", "Direct Expenses", cost_category="Equipment Hire")
	if frappe.db.exists("Account", f"Freight and Forwarding Charges - {AB}"):
		frappe.db.set_value("Account", f"Freight and Forwarding Charges - {AB}", "custom_cost_category", "Transport")
	else:
		acct("Freight and Forwarding Charges", "Indirect Expenses", cost_category="Transport")
	for n in ("PF Payable", "ESIC Payable", "Professional Tax Payable", "Worker Advances Recoverable", "Output Pay Expense", "Overtime Expense"):
		acct(n, "Current Liabilities" if "Payable" in n else ("Current Assets" if "Recoverable" in n else "Direct Expenses"))
	co = frappe.get_doc("Company", CO)
	co.default_deferred_revenue_account = f"Deferred Revenue - {AB}"
	co.default_deferred_expense_account = co.default_deferred_expense_account or None
	co.save()
	st = frappe.get_doc("Accounts Settings")
	st.automatically_process_deferred_accounting_entry = 1
	st.book_deferred_entries_based_on = "Months"
	st.save()
	for it in frappe.get_all("Item", filters={"custom_tracking": "Rentable Shed Product"}, pluck="name"):
		d = frappe.get_doc("Item", it)
		if not d.item_defaults:
			d.append("item_defaults", {"company": CO, "income_account": f"Rental Income - {AB}", "default_warehouse": None})
		d.enable_deferred_revenue = 1
		d.no_of_months = 1
		d.deferred_revenue_account = f"Deferred Revenue - {AB}"
		d.flags.ignore_validate = False
		d.save()


@step
def warehouses():
	ab = AB
	for n, grp in [("Yard", 0), ("Scrap and Loss", 0), ("Job Work - Sharma Fabricators", 0), ("Job Work - Patil Refurbishers", 0)]:
		if not frappe.db.exists("Warehouse", f"{n} - {ab}"):
			frappe.get_doc({"doctype": "Warehouse", "warehouse_name": n, "company": CO, "parent_warehouse": f"All Warehouses - {ab}"}).insert()
	frappe.db.set_value("Warehouse", f"Goods In Transit - {ab}", "warehouse_type", "Transit")
	for n in ("Job Work - Sharma Fabricators", "Job Work - Patil Refurbishers"):
		frappe.db.set_value("Warehouse", f"{n} - {ab}", "is_group", 0)
	if not frappe.db.exists("Supplier", "Sharma Fabricators"):
		for s in ("Sharma Fabricators", "Patil Refurbishers"):
			frappe.get_doc({"doctype": "Supplier", "supplier_name": s, "supplier_group": "All Supplier Groups", "supplier_type": "Company", "is_transporter": 0}).insert()
	for s in ("Rajdhani Roadways", "Konkan Transport Co"):
		if not frappe.db.exists("Supplier", s):
			frappe.get_doc({"doctype": "Supplier", "supplier_name": s, "supplier_group": "All Supplier Groups", "supplier_type": "Company", "is_transporter": 1}).insert()
	for s, g in (("Bamboo & Timber Traders", "All Supplier Groups"), ("Tarpaulin Mills Pvt Ltd", "All Supplier Groups"), ("Steel Fabrication Works", "All Supplier Groups")):
		if not frappe.db.exists("Supplier", s):
			frappe.get_doc({"doctype": "Supplier", "supplier_name": s, "supplier_group": g, "supplier_type": "Company"}).insert()


@step
def email_templates():
	if not frappe.db.exists("Email Template", "First Reply - Shed Enquiry"):
		frappe.get_doc({"doctype": "Email Template", "name": "First Reply - Shed Enquiry", "subject": "Your shed enquiry - Shivji Valji Sheds",
			"use_html": 1, "response_html": "<p>Dear {{ lead.first_name }},</p><p>Thank you for your enquiry about {{ product or 'our shed solutions' }}. Shivji Valji Sheds has been erecting temporary and industrial sheds since 1910. "
			"Our team will visit your site free of charge and revert within 48 hours.</p><p>Please find our brochure and case studies attached.</p><p>Regards,<br>Shivji Valji Sheds Pvt. Ltd.<br>info@shivjivalji.com</p>"}).insert()
	for n in ("Contract End Reminder", "Collection Reminder 1", "PO Amendment Request"):
		if not frappe.db.exists("Email Template", n):
			frappe.get_doc({"doctype": "Email Template", "name": n, "subject": n, "use_html": 1, "response_html": f"<p>Dear {{{{ customer }}}},</p><p>{n}.</p>"}).insert()
	# R007: mailbox -> Lead (disabled placeholder until credentials are provided)
	if not frappe.db.exists("Email Account", "Enquiries Mailbox"):
		frappe.get_doc({"doctype": "Email Account", "email_account_name": "Enquiries Mailbox", "email_id": "enquiries@shivjivalji.com", "enable_incoming": 0, "enable_outgoing": 0, "append_to": "Lead",
			"create_contact": 1, "default_incoming": 0}).insert(ignore_permissions=True, ignore_mandatory=True)


@step
def workflows():
	def state(n, style="Primary"):
		if not frappe.db.exists("Workflow State", n):
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": n, "style": style}).insert()

	def action(n):
		if not frappe.db.exists("Workflow Action Master", n):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": n}).insert()

	def wf(name, dt, states, transitions, state_field="workflow_state"):
		if frappe.db.exists("Workflow", name):
			frappe.delete_doc("Workflow", name, force=1)
		for s, *_ in states:
			state(s)
		for t in transitions:
			action(t[2])
		d = frappe.get_doc({"doctype": "Workflow", "workflow_name": name, "document_type": dt, "is_active": 1, "workflow_state_field": state_field, "send_email_alert": 1,
			"states": [{"state": s, "doc_status": str(ds), "allow_edit": role} for s, ds, role in states],
			"transitions": [{"state": a, "action": act, "next_state": b, "allowed": role, "allow_self_approval": 1, **({"condition": cond} if cond else {})} for a, b, act, role, cond in transitions]})
		d.insert(ignore_permissions=True)

	wf("Customer Approval", "Customer", [("Draft", 0, "Sales User"), ("Pending Owner Approval", 0, "Sales Manager"), ("Approved", 0, "Sales Manager"), ("Rejected", 0, "Sales Manager")],
		[("Draft", "Pending Owner Approval", "Request Approval", "Sales User", None), ("Pending Owner Approval", "Approved", "Approve", "Sales Manager", None),
		 ("Pending Owner Approval", "Rejected", "Reject", "Sales Manager", None), ("Rejected", "Draft", "Revise", "Sales User", None)])
	wf("Quotation Pricing Approval", "Quotation", [("Draft", 0, "Sales User"), ("Pending Manager Approval", 0, "Sales Manager"), ("Pending Director Approval", 0, "Director"), ("Approved", 1, "Sales Manager"), ("Rejected Price", 0, "Sales User")],
		[("Draft", "Approved", "Approve (at target)", "Sales User", 'doc.custom_pricing_band in ("At / Above Target", "", None)'),
		 ("Draft", "Pending Manager Approval", "Send for Manager Approval", "Sales User", 'doc.custom_pricing_band == "Below Target"'),
		 ("Draft", "Pending Director Approval", "Send for Director Approval", "Sales User", 'doc.custom_pricing_band == "Below Floor"'),
		 ("Pending Manager Approval", "Approved", "Approve Price", "Sales Manager", None), ("Pending Manager Approval", "Rejected Price", "Reject Price", "Sales Manager", None),
		 ("Pending Director Approval", "Approved", "Approve Price", "Director", None), ("Pending Director Approval", "Rejected Price", "Reject Price", "Director", None), ("Rejected Price", "Draft", "Revise", "Sales User", None)])
	wf("Purchase Order Approval", "Purchase Order", [("Draft", 0, "Purchase User"), ("Pending Approval", 0, "Purchase Manager"), ("Approved", 1, "Purchase Manager"), ("Rejected", 0, "Purchase User")],
		[("Draft", "Approved", "Approve (within limit)", "Purchase User", "doc.grand_total <= 25000"), ("Draft", "Pending Approval", "Send for Approval", "Purchase User", "doc.grand_total > 25000"),
		 ("Pending Approval", "Approved", "Approve", "Purchase Manager", "doc.grand_total <= 200000"), ("Pending Approval", "Approved", "Approve (Director)", "Director", None),
		 ("Pending Approval", "Rejected", "Reject", "Purchase Manager", None), ("Rejected", "Draft", "Revise", "Purchase User", None)])
	wf("Payment Approval", "Payment Entry", [("Draft", 0, "Accounts User"), ("Pending Approval", 0, "Accounts Manager"), ("Approved", 1, "Accounts Manager"), ("Rejected", 0, "Accounts User")],
		[("Draft", "Approved", "Release (receipts / small)", "Accounts User", 'doc.payment_type != "Pay" or doc.paid_amount <= 25000'), ("Draft", "Pending Approval", "Send for Approval", "Accounts User", 'doc.payment_type == "Pay" and doc.paid_amount > 25000'),
		 ("Pending Approval", "Approved", "Approve Payment", "Accounts Manager", "doc.paid_amount <= 500000"), ("Pending Approval", "Approved", "Approve Large Payment", "Finance Controller", None),
		 ("Pending Approval", "Rejected", "Reject", "Accounts Manager", None), ("Rejected", "Draft", "Revise", "Accounts User", None)])
	wf("Site Advance Approval", "Employee Advance", [("Draft", 0, "Employee"), ("Pending Approval", 0, "Operations Manager"), ("Approved", 1, "Operations Manager"), ("Rejected", 0, "Employee")],
		[("Draft", "Pending Approval", "Request Advance", "Employee", None), ("Pending Approval", "Approved", "Approve", "Operations Manager", "doc.advance_amount <= 50000"), ("Pending Approval", "Approved", "Approve (Director)", "Director", None),
		 ("Pending Approval", "Rejected", "Reject", "Operations Manager", None)])
	wf("Vendor Onboarding Approval", "Supplier", [("Draft", 0, "Purchase User"), ("Pending Approval", 0, "Purchase Manager"), ("Approved", 0, "Purchase Manager"), ("Rejected", 0, "Purchase Manager")],
		[("Draft", "Pending Approval", "Request Approval", "Purchase User", None), ("Pending Approval", "Approved", "Approve Vendor", "Purchase Manager", None), ("Pending Approval", "Rejected", "Reject", "Purchase Manager", None)])
	wf("Early Start Approval Flow", "Early Start Approval", [("Pending", 0, "Operations Manager"), ("Approved", 0, "Director"), ("Rejected", 0, "Director")],
		[("Pending", "Approved", "Approve Early Start", "Director", None), ("Pending", "Rejected", "Reject", "Director", None), ("Pending", "Approved", "Approve Early Start (Ops, small risk)", "Operations Manager", "doc.risk_value <= 500000")])
	wf("Hiring Approval", "Job Offer", [("Draft", 0, "HR User"), ("Pending Approval", 0, "HR Manager"), ("Approved", 1, "HR Manager")],
		[("Draft", "Pending Approval", "Send for Approval", "HR User", None), ("Pending Approval", "Approved", "Approve Hiring", "HR Manager", None)])
	wf("Salary Change Approval", "Salary Structure Assignment", [("Draft", 0, "HR User"), ("Pending Approval", 0, "HR Manager"), ("Approved", 1, "HR Manager")],
		[("Draft", "Pending Approval", "Send for Approval", "HR User", None), ("Pending Approval", "Approved", "Approve Salary", "HR Manager", None)])
	# existing records
	for dt, s in (("Customer", "Approved"), ("Early Start Approval", "Pending")):
		frappe.db.sql(f"update `tab{dt}` set workflow_state=%s where ifnull(workflow_state,'')=''", s)
	frappe.db.sql("update tabQuotation set workflow_state='Approved' where docstatus=1 and ifnull(workflow_state,'')=''")
	frappe.db.sql("update tabQuotation set workflow_state='Draft' where docstatus=0 and ifnull(workflow_state,'')=''")


@step
def authority_matrix():
	rows = [("Purchase Order", "Purchase Order", "grand_total", 0, 200000, "Purchase Manager", "Director", 1), ("Purchase Order", "Purchase Order", "grand_total", 200000.01, 0, "Director", "", 1),
		("Payment", "Payment Entry", "paid_amount", 0, 500000, "Accounts Manager", "Finance Controller", 1), ("Payment", "Payment Entry", "paid_amount", 500000.01, 0, "Finance Controller", "", 1),
		("Pricing / Discount", "Quotation", "grand_total", 0, 2500000, "Sales Manager", "Director", 1), ("Pricing / Discount", "Quotation", "grand_total", 2500000.01, 0, "Director", "", 1),
		("Site Advance", "Employee Advance", "advance_amount", 0, 50000, "Operations Manager", "Director", 1), ("Site Advance", "Employee Advance", "advance_amount", 50000.01, 0, "Director", "", 1),
		("Write-off", "Journal Entry", "total_debit", 0, 10000, "Accounts Manager", "Finance Controller", 1), ("Write-off", "Journal Entry", "total_debit", 10000.01, 0, "Finance Controller", "", 1),
		("Vendor Onboarding", "Supplier", "", 0, 0, "Purchase Manager", "", 0), ("Credit Terms", "Customer", "", 0, 0, "Sales Manager", "Director", 0),
		("Hiring", "Job Offer", "", 0, 0, "HR Manager", "", 0), ("Salary Change", "Salary Structure Assignment", "base", 0, 0, "HR Manager", "Director", 0), ("Work Before Final PO", "Early Start Approval", "risk_value", 0, 500000, "Operations Manager", "Director", 0)]
	if frappe.db.count("Authority Matrix"):
		return
	for sub, dt, fld, mn, mx, role, esc, enf in rows:
		d = frappe.get_doc({"doctype": "Authority Matrix", "subject": sub, "doctype_name": dt, "amount_field": fld, "min_amount": mn, "max_amount": mx, "approver_role": role, "enforce": enf})
		if esc:
			d.escalation_role = esc
		d.insert()


@step
def policies_and_templates():
	for c, mx, mshed in (("Travel", 5000, 0), ("Food", 1500, 800), ("Local Conveyance", 2000, 0), ("Site Consumables", 20000, 5000), ("Accommodation", 3500, 0)):
		if not frappe.db.exists("Expense Claim Type", c):
			frappe.get_doc({"doctype": "Expense Claim Type", "expense_type": c}).insert()
		if not frappe.db.exists("Expense Policy", c):
			frappe.get_doc({"doctype": "Expense Policy", "category": c, "expense_claim_type": c, "max_per_claim": mx, "max_per_shed_per_day": mshed, "bill_required_above": 200}).insert()
	tmpl = {"Erection": ["Foundation / anchor points marked", "Posts / poles vertical", "Truss / frame connections tightened", "Roof fixing complete", "Safety harness used"],
		"Anchoring": ["Guy ropes tensioned", "Anchor depth as per design", "Wind-zone anchoring (IS 875)", "Pull-test done"],
		"Handover": ["Area as per PO", "Drainage / slope checked", "Fire & safety signage", "Client walk-through done", "Handover certificate signed"],
		"Dismantling": ["Utilities isolated", "Material counted and sorted", "Damaged items tagged", "Site cleared", "Return transport booked"],
		"Audit Visit": ["Crew attendance matches report", "PPE in use", "Diary and photos updated", "Open issues reviewed"]}
	for st, items in tmpl.items():
		if not frappe.db.exists("Site Checklist Template", st):
			frappe.get_doc({"doctype": "Site Checklist Template", "stage": st, "items": [{"check": i, "critical": 1 if ("Safety" in i or "anchor" in i.lower() or "Guy" in i) else 0} for i in items]}).insert()
	for t, tx in (("Terms - Shed Rental", "<ol><li>Rent is payable monthly in advance as per billing schedule.</li><li>Minimum rental period as per PO; extension at agreed rate.</li><li>Client to provide clear, levelled site and access.</li><li>Material remains property of Shivji Valji Sheds; loss/damage chargeable.</li><li>GST extra as applicable.</li><li>Quotation valid as stated.</li></ol>"),):
		if not frappe.db.exists("Terms and Conditions", t):
			frappe.get_doc({"doctype": "Terms and Conditions", "title": t, "terms": tx, "selling": 1, "buying": 0}).insert()
	for n in ("Bamboo Frame Specialist", "Tarpaulin Welding", "MS Truss Erection", "Working at Height", "Scaffolding", "Crane / Lifting Gear Operation"):
		if not frappe.db.exists("Skill", n):
			frappe.get_doc({"doctype": "Skill", "skill_name": n}).insert()
	for n, desc in (("Sheds Rental - Standard Price List", ""),):
		pass


@step
def payroll_config():
	ab = AB
	def sc(name, typ, formula=None, cond=None, acct_name=None, abbr=None, dep=0, add_sal=0):
		if frappe.db.exists("Salary Component", name):
			return
		d = {"doctype": "Salary Component", "salary_component": name, "type": typ, "salary_component_abbr": abbr or "".join(w[0] for w in name.split())[:4].upper(), "is_tax_applicable": 0, "depends_on_payment_days": dep, "is_additional_salary": add_sal}
		if formula:
			d.update({"amount_based_on_formula": 1, "formula": formula})
		if cond:
			d["condition"] = cond
		if acct_name:
			d["accounts"] = [{"company": CO, "account": f"{acct_name} - {ab}"}]
		frappe.get_doc(d).insert()
	sc("Daily Wages", "Earning", "custom_daily_rate * payment_days", None, "Salary", "DW", 0)
	sc("Monthly Basic", "Earning", "base", None, "Salary", "MB", 1)
	sc("Overtime Pay", "Earning", None, None, "Overtime Expense", "OT", 0, 1)
	sc("Site Allowance", "Earning", None, None, "Salary", "SA", 0, 1)
	sc("Output Pay", "Earning", None, None, "Output Pay Expense", "OP", 0, 1)
	sc("PF Employee", "Deduction", "min(0.12 * gross_pay, 1800)", "gross_pay > 0", "PF Payable", "PF")
	sc("ESIC Employee", "Deduction", "0.0075 * gross_pay", "gross_pay <= 21000", "ESIC Payable", "ESIC")
	sc("Professional Tax", "Deduction", "200", "gross_pay >= 10000", "Professional Tax Payable", "PT")
	sc("Advance Recovery", "Deduction", None, None, "Worker Advances Recoverable", "ADV", 0, 1)
	def ss(name, earn, ded, based_ts=0):
		if frappe.db.exists("Salary Structure", name):
			return
		d = frappe.get_doc({"doctype": "Salary Structure", "name": name, "company": CO, "is_active": "Yes", "payroll_frequency": "Monthly", "currency": "INR",
			"earnings": [{"salary_component": c} for c in earn], "deductions": [{"salary_component": c} for c in ded]})
		d.insert()
		d.submit()
	ss("Daily Wage Worker", ["Daily Wages"], ["PF Employee", "ESIC Employee", "Professional Tax"])
	ss("Monthly Staff", ["Monthly Basic"], ["PF Employee", "ESIC Employee", "Professional Tax"])
	ss("Output Based Worker", ["Daily Wages"], ["PF Employee", "ESIC Employee", "Professional Tax"])
	if not frappe.db.exists("Holiday List", "SVS 2026-27"):
		frappe.get_doc({"doctype": "Holiday List", "holiday_list_name": "SVS 2026-27", "from_date": "2026-04-01", "to_date": "2027-03-31", "weekly_off": "Sunday"}).insert()
		frappe.db.set_value("Company", CO, "default_holiday_list", "SVS 2026-27")
	for d, role in (("Operations", ""), ("Sales", ""), ("Accounts", ""), ("Stores", ""), ("Site Crew", "")):
		if not frappe.db.exists("Department", f"{d} - {AB}"):
			frappe.get_doc({"doctype": "Department", "department_name": d, "company": CO, "parent_department": "All Departments"}).insert()


@step
def inter_company_and_dunning():
	for n, a in (("Shivji Valji Tarpaulin Industries (Demo)", "SVT"), ("Shivji Valji Infra Services (Demo)", "SVI")):
		if not frappe.db.exists("Company", n):
			frappe.get_doc({"doctype": "Company", "company_name": n, "abbr": a, "default_currency": "INR", "country": "India", "create_chart_of_accounts_based_on": "Standard Template", "chart_of_accounts": "Standard"}).insert()
		if not frappe.db.exists("Customer", {"represents_company": n}):
			c = frappe.get_doc({"doctype": "Customer", "customer_name": n, "customer_type": "Company", "customer_group": "Legal Entity", "territory": "India", "is_internal_customer": 1, "represents_company": n})
			c.flags.ignore_mandatory = True
			c.append("companies", {"company": CO})
			c.insert()
			frappe.db.set_value("Customer", c.name, "workflow_state", "Approved")
		if not frappe.db.exists("Supplier", {"represents_company": n}):
			s = frappe.get_doc({"doctype": "Supplier", "supplier_name": n, "supplier_group": "All Supplier Groups", "is_internal_supplier": 1, "represents_company": n, "supplier_type": "Company"})
			s.append("companies", {"company": CO})
			s.insert()
			frappe.db.set_value("Supplier", s.name, "workflow_state", "Approved")
	frappe.db.sql("update tabSupplier set workflow_state='Approved' where ifnull(workflow_state,'')=''")
	for n, rate, letter in (("First Reminder", 0, "<p>Our invoice is past due. Kindly arrange payment.</p>"), ("Second Reminder", 0, "<p>Second reminder: invoice remains unpaid.</p>"), ("Final Notice (with interest)", 18, "<p>Final notice. Late-payment interest as per contract is applicable.</p>")):
		if not frappe.db.exists("Dunning Type", n):
			frappe.get_doc({"doctype": "Dunning Type", "dunning_type": n, "company": CO, "rate_of_interest": rate, "dunning_fee": 0, "body_text": letter, "is_default": 0,
				"dunning_letter_text": [{"language": "en", "body_text": letter, "closing_text": "Regards, Accounts"}]}).insert()


@step
def stores_quality_procurement():
	for p in ("Test certificate matches material grade", "Dimensions / GSM within tolerance"):
		if not frappe.db.exists("Quality Inspection Parameter", p):
			frappe.get_doc({"doctype": "Quality Inspection Parameter", "parameter": p}).insert()
	if not frappe.db.exists("Quality Inspection Template", "Incoming Material - Test Certificate"):
		frappe.get_doc({"doctype": "Quality Inspection Template", "quality_inspection_template_name": "Incoming Material - Test Certificate",
			"item_quality_inspection_parameter": [{"specification": "Test certificate matches material grade", "value": "Matches"}, {"specification": "Dimensions / GSM within tolerance", "value": "Within tolerance"}]}).insert()
	for code in ("MAT-SER-001", "MAT-BLK-002", "MAT-BLK-003"):
		frappe.db.set_value("Item", code, {"inspection_required_before_purchase": 1, "quality_inspection_template": "Incoming Material - Test Certificate"})
	frappe.db.set_value("Item", "MAT-BLK-002", {"custom_third_party_test_days": 180})
	frappe.db.set_value("Item", "MAT-BLK-003", {"custom_third_party_test_days": 365})
	for code, norm, ret in (("MAT-CON-001", 0.8, 0), ("MAT-BLK-002", 0, 0)):
		frappe.db.set_value("Item", code, "custom_consumption_norm", norm)
	frappe.db.set_value("Item", "MAT-SER-001", "has_serial_no", 0)
	bs = frappe.get_doc("Buying Settings")
	bs.maintain_same_rate = 1
	bs.save()
	if not frappe.db.exists("Supplier Scorecard", "Material Suppliers"):
		try:
			sc = frappe.get_doc({"doctype": "Supplier Scorecard", "supplier": "Tarpaulin Mills Pvt Ltd", "period": "Per Month", "weighting_function": "{total_score} * max( 0, min ( 1 , (12 - {period_number}) / 12) )",
				"standings": [{"standing_name": "Good", "min_grade": 70, "max_grade": 100, "standing_color": "Green", "prevent_pos": 0, "prevent_rfqs": 0}, {"standing_name": "Poor", "min_grade": 0, "max_grade": 69.99, "standing_color": "Red", "prevent_pos": 0, "prevent_rfqs": 0}],
				"criteria": [{"criteria_name": "Quality of Goods", "weight": 50, "max_score": 100, "formula": "(1 - {quality_rejected_pct}/100) * 100" if False else "100"}, {"criteria_name": "Delivery Timeliness", "weight": 50, "max_score": 100, "formula": "100"}]})
			sc.flags.ignore_mandatory = True
			sc.insert()
		except Exception:
			pass
	if not frappe.db.exists("Asset Category", "Lifting Gear & Tools"):
		frappe.get_doc({"doctype": "Asset Category", "asset_category_name": "Lifting Gear & Tools", "accounts": [{"company_name": CO, "fixed_asset_account": frappe.db.get_value("Account", {"company": CO, "account_type": "Fixed Asset", "is_group": 0}, "name"),
			"accumulated_depreciation_account": frappe.db.get_value("Account", {"company": CO, "account_type": "Accumulated Depreciation", "is_group": 0}, "name"), "depreciation_expense_account": frappe.db.get_value("Account", {"company": CO, "account_type": "Depreciation", "is_group": 0}, "name")}]}).insert()


@step
def bank_config():
	if not frappe.db.exists("Bank", "HDFC Bank (Demo)"):
		frappe.get_doc({"doctype": "Bank", "bank_name": "HDFC Bank (Demo)"}).insert()
	acc = frappe.db.get_value("Account", {"company": CO, "account_type": "Bank", "is_group": 0}, "name")
	if acc and not frappe.db.exists("Bank Account", {"account": acc}):
		frappe.get_doc({"doctype": "Bank Account", "account_name": "SVS Current Account", "bank": "HDFC Bank (Demo)", "account": acc, "company": CO, "is_company_account": 1, "is_default": 1, "bank_account_no": "50200012345678"}).insert()
	tds = f"TDS Receivable - {AB}"
	st = frappe.get_doc("Accounts Settings")
	st.save()
	frappe.db.set_single_value("Accounts Settings", "allow_multi_currency_invoices_against_single_party_account", 0)


def run():
	for fn in (settings_and_rules, accounts_and_deferral, warehouses, email_templates, workflows, authority_matrix, policies_and_templates, payroll_config, inter_company_and_dunning, stores_quality_procurement, bank_config):
		fn()
	print("\n".join(f"{n}: {r}" for n, r in RESULTS))
