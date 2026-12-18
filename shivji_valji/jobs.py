"""Scheduled jobs and briefs (R048, R051, R116)."""
import frappe
from frappe.utils import add_days, cint, date_diff, flt, getdate, nowdate

from shivji_valji import finance, hr, ops, sales


def daily():
	for fn in (sales.contract_end_alerts, sales.touch_cadence_job, sales.stale_deals_job, sales.auto_opportunities, sales.po_consumption_alerts, sales.refresh_account_health,
			hr.expiry_alerts, ops.generate_pm_tasks, ops.third_party_test_alerts, ops.generate_compliance_calendar, finance.month_end_jobs, finance.refresh_all_sheds,
			promise_to_pay_job, collection_reminders, make_daily_briefs):
		try:
			fn()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Daily job failed: {fn.__name__}")
	try:
		from shivji_valji.billing import generate_due_invoices

		generate_due_invoices()
		frappe.db.commit()
	except Exception:
		frappe.log_error(title="generate_due_invoices failed")


def weekly():
	try:
		make_brief("Weekly Sales Pipeline", "Sales Manager")
		make_brief("Weekly Collections", "Accounts Manager")
		make_brief("Weekly Flash", "Director")
	except Exception:
		frappe.log_error(title="Weekly briefs failed")


# ---------- R048 promise-to-pay ----------
def promise_to_pay_job():
	st = frappe.get_cached_doc("Shivji Valji Settings")
	for p in frappe.get_all("Promise to Pay", filters={"status": "Open", "promised_date": ["<", add_days(nowdate(), -cint(st.promise_grace_days))]}, fields=["name", "sales_invoice", "customer", "promised_amount"]):
		out = frappe.db.get_value("Sales Invoice", p.sales_invoice, "outstanding_amount")
		if flt(out) <= 0:
			frappe.db.set_value("Promise to Pay", p.name, "status", "Kept")
		else:
			frappe.db.set_value("Promise to Pay", p.name, {"status": "Broken", "escalated": 1})
			for u in frappe.get_all("Has Role", filters={"role": st.collection_escalation_role, "parenttype": "User"}, pluck="parent")[:3] or ["Administrator"]:
				frappe.get_doc({"doctype": "ToDo", "allocated_to": u, "description": f"BROKEN PROMISE: {p.customer} promised {p.promised_amount} on {p.sales_invoice} - escalate", "reference_type": "Promise to Pay", "reference_name": p.name}).insert(ignore_permissions=True)


def collection_reminders():
	"""Reminder sequence at 7/15/30 days overdue, each sent as a reply on one thread per invoice."""
	for si in frappe.get_all("Sales Invoice", filters={"docstatus": 1, "outstanding_amount": [">", 0], "due_date": ["<", nowdate()]}, fields=["name", "customer", "due_date", "outstanding_amount"]):
		d = date_diff(nowdate(), si.due_date)
		if d in (7, 15, 30):
			from shivji_valji.drafts import make_draft

			make_draft("Collection Reminder", "Sales Invoice", si.name)


# ---------- briefs (data-driven) ----------
def money(v):
	return frappe.utils.fmt_money(flt(v), currency="INR")


def brief_content(kind):
	t = nowdate()
	if kind in ("Daily Collections", "Weekly Collections"):
		rows = frappe.db.sql("select customer, sum(outstanding_amount) amt, max(datediff(curdate(), due_date)) age from `tabSales Invoice` where docstatus=1 and outstanding_amount>0 and due_date<curdate() group by customer order by amt desc limit 10", as_dict=1)
		broken = frappe.get_all("Promise to Pay", filters={"status": "Broken"}, fields=["customer", "promised_amount", "promised_date"])
		tot = frappe.db.sql("select sum(outstanding_amount) from `tabSales Invoice` where docstatus=1 and outstanding_amount>0 and due_date<curdate()")[0][0]
		return f"<h4>Overdue receivables: {money(tot)}</h4><ul>" + "".join(f"<li>{r.customer}: {money(r.amt)} (oldest {r.age}d)</li>" for r in rows) + "</ul><h4>Broken promises</h4><ul>" + "".join(f"<li>{b.customer}: {money(b.promised_amount)} promised {b.promised_date}</li>" for b in broken) + "</ul>"
	if kind == "Daily Site & Attendance":
		r = frappe.db.sql("select count(*), sum(headcount), sum(system_headcount), sum(abs(headcount_variance)) from `tabSite Daily Report` where report_date=%s and docstatus=1", t)[0]
		missing = frappe.db.sql("select shed_name from tabShed where status in ('Live','Extension') and name not in (select shed from `tabSite Daily Report` where report_date=%s and docstatus=1)", t)
		return f"<h4>Site reports today: {r[0]}</h4><p>Headcount (supervisor): {r[1] or 0}; attendance app: {r[2] or 0}; variance: {r[3] or 0}</p><h4>No report received</h4><ul>" + "".join(f"<li>{m[0]}</li>" for m in missing) + "</ul>"
	if kind == "Daily Cash & Billing":
		unb = frappe.db.count("Sales Invoice", {"docstatus": 0})
		due = frappe.db.sql("select count(*) from `tabBilling Milestone` where invoiced=0 and due_date<=%s", t)[0][0]
		recd = frappe.db.sql("select sum(paid_amount) from `tabPayment Entry` where docstatus=1 and payment_type='Receive' and posting_date=%s", t)[0][0]
		return f"<p>Receipts today: {money(recd)}</p><p>Draft invoices awaiting review: {unb}</p><p>Billing milestones due and not invoiced: {due}</p>"
	if kind == "Daily Exceptions":
		return (f"<p>Open billing flags: {frappe.db.count('Billing Flag', {'status': 'Open'})}</p><p>Authority violations (7d): {frappe.db.count('Authority Violation', {'creation': ['>', add_days(t, -7)]})}</p>"
			f"<p>Overdue PM tasks: {frappe.db.count('Preventive Maintenance Task', {'status': 'Overdue'})}</p><p>Open site issues: {frappe.db.count('Site Issue', {'status': ['!=', 'Closed']})}</p>")
	if kind == "Weekly Sales Pipeline":
		ld = frappe.db.count("Lead", {"status": ["in", ["Lead", "Open", "Replied", "Opportunity"]]})
		q = frappe.db.sql("select count(*), sum(grand_total) from tabQuotation where docstatus=1 and status='Open'")[0]
		return f"<p>Open leads: {ld}</p><p>Open quotes: {q[0]} worth {money(q[1])}</p><p>Contracts ending within 60 days: {frappe.db.count('Shed', {'status': ['in', ['Live', 'Extension']], 'days_to_end': ['<=', 60]})}</p>"
	if kind == "Weekly Flash":
		live = frappe.db.sql("select count(*), sum(area_sqft), sum(monthly_revenue) from tabShed where status in ('Live','Extension')")[0]
		return f"<p>Live sheds: {live[0]} | area {flt(live[1]):,.0f} sq ft | monthly rental {money(live[2])}</p>" + brief_content("Weekly Collections") + brief_content("Weekly Sales Pipeline")
	return ""


def make_brief(kind, role):
	d = frappe.get_doc({"doctype": "Business Brief", "brief_type": kind, "audience_role": role, "content": brief_content(kind)})
	d.insert(ignore_permissions=True)
	users = [u for u in frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent") if u not in ("Administrator", "Guest")]
	emails = [frappe.db.get_value("User", u, "email") for u in users]
	if emails:
		try:
			frappe.sendmail(recipients=emails, subject=f"{kind} - {nowdate()}", message=d.content, delayed=True)
			d.db_set("sent", 1)
		except Exception:
			pass  # no outgoing email account configured yet; the brief is still stored and visible in the system
	return d.name


def make_daily_briefs():
	for kind, role in (("Daily Site & Attendance", "Operations Manager"), ("Daily Cash & Billing", "Accounts Manager"), ("Daily Exceptions", "Director"), ("Daily Collections", "Collections Executive")):
		make_brief(kind, role)
