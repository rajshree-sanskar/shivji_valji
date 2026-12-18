"""Task hand-off: when an order moves forward, the next person gets a task on their My Work board and a notification.

Chain for an advance-term order (who gets each step and the days allowed are editable in "Task Hand-off Settings"):
  1 Sales Order submitted      -> Sales:      Verify client PO and attach copy
  2 Sales Order submitted      -> Approver:   Approve sales order            (only when the Authority Matrix has a band for Sales Order)
  3 Sales Order submitted      -> Billing:    Raise advance invoice
  4 Advance invoice raised     -> Sales:      Send invoice and follow up payment
  5 Advance invoice raised     -> Accounts:   Confirm payment received
  6 Payment Entry submitted    -> Approver:   Approve payment receipt        (Authority Matrix band, else Accounts Manager)
  7 Payment Entry submitted    -> Operations: Plan material                  (links to the Sales Order and shed)
  8 Plan material task closed  -> Operations: Dispatch material
  9 Material sent to site      -> Operations: Confirm receipt at site
 10 Handover Pack signed       -> Billing:    Start monthly billing
A new step closes the open earlier steps of the same order it replaces. Hook functions never raise.
"""
import functools
import re

import frappe
from frappe.utils import add_days, flt, fmt_money, nowdate

S_PO, S_APPR, S1, S2, S_PAYC, S_PAYA, S3, S_DISP, S4, S5 = ("Verify client PO", "Approve sales order", "Raise advance invoice", "Send invoice and follow up payment", "Confirm payment received",
	"Approve payment receipt", "Plan material", "Dispatch material", "Confirm receipt at site", "Start monthly billing")
OLD_S3 = "Plan material and dispatch"
LATER_THAN_PROFORMA = (S_PAYA, S3, S_DISP, S4, S5, OLD_S3)

# step, role, user, due days, wording
DEFAULTS = [
	(S_PO, "Sales User", None, 1, "Verify client PO and attach copy"),
	(S_APPR, None, None, 1, "Approve sales order"),
	(S1, "Billing Executive", None, 0, "Raise the advance invoice"),
	(S2, None, "admin@shivjivalji.com", 2, "Send the invoice to the client and follow up the payment"),
	(S_PAYC, "Accounts User", None, 2, "Confirm payment received"),
	(S_PAYA, "Accounts Manager", None, 1, "Approve payment receipt"),
	(S3, "Operations Manager", None, 2, "Plan material"),
	(S_DISP, "Operations Manager", None, 2, "Dispatch material"),
	(S4, "Operations Manager", None, 1, "Confirm receipt at site and mobilise the crew"),
	(S5, "Billing Executive", None, 1, "Start monthly billing"),
]
MARK = "<!--handoff:"  # hidden tag at the end of the ToDo text: <!--handoff:<order>|<step>--> so the chain of one order can be found again
TAG = re.compile(r"<!--handoff:(.*?)\|(.*?)-->")


def safe(fn):
	"""Hook wrapper: a hand-off problem must never block the real transaction."""
	@functools.wraps(fn)
	def wrapper(*a, **k):
		try:
			return fn(*a, **k)
		except Exception:
			frappe.log_error(title=f"Task hand-off failed: {fn.__name__}")
	return wrapper


def seed_settings():
	"""Create the stage rows, or add the missing ones (in chain order); existing owners and days are kept."""
	s = frappe.get_doc("Task Hand-off Settings")
	have = {r.stage: r for r in s.get("stages") or []}
	if OLD_S3 in have and S3 not in have:
		have[OLD_S3].stage = S3
		have[S3] = have.pop(OLD_S3)
	changed = False
	for st, role, user, days, text in DEFAULTS:
		if st not in have:
			s.append("stages", {"stage": st, "role": role, "user": user, "due_days": days, "task_text": text})
			changed = True
	order = [d[0] for d in DEFAULTS]
	rows = sorted(s.stages, key=lambda r: order.index(r.stage) if r.stage in order else 99)
	if changed or [r.stage for r in rows] != [r.stage for r in s.stages] or OLD_S3 in [r.stage for r in s.stages]:
		s.stages = []
		for i, r in enumerate(rows, 1):
			r.idx = i
			s.append("stages", r)
		s.flags.ignore_validate = False
		s.save(ignore_permissions=True)
	return s


def _row(stage):
	for r in frappe.get_cached_doc("Task Hand-off Settings").get("stages") or []:
		if r.stage == stage:
			return r
	d = next(x for x in DEFAULTS if x[0] == stage)
	return frappe._dict(stage=stage, role=d[1], user=d[2], due_days=d[3], task_text=d[4])


def resolve_user(role_or_user):
	"""A user id is used as it is; a role gives the enabled person with that role who has the fewest open tasks."""
	if role_or_user and frappe.db.exists("User", {"name": role_or_user, "enabled": 1}):
		return role_or_user
	if role_or_user and frappe.db.exists("Role", role_or_user):
		users = frappe.db.sql_list("select distinct u.name from tabUser u join `tabHas Role` r on r.parent=u.name and r.parenttype='User' where r.role=%s and u.enabled=1 and u.name not in ('Administrator','Guest')", role_or_user)
		if users:
			load = dict(frappe.db.sql("select allocated_to, count(*) from tabToDo where status='Open' and allocated_to in %s group by allocated_to", [users]) or [])
			return sorted(users, key=lambda u: (load.get(u, 0), u))[0]
	return "Administrator"


def assign(ref_doctype, ref_name, stage, description, role_or_user=None, due_days=None, order=None, close=None, once=False):
	"""Create the task for this step and notify the assignee; return the ToDo name.
	close: steps of this order to close (None = every open step of the order). once: never create it twice for the same document."""
	row = _row(stage)
	to = role_or_user or row.user or row.role
	days = row.due_days if due_days is None else due_days
	order = order or ref_name
	key = f"{MARK}{order}|{stage}-->"
	same = {"description": ["like", f"%{key}"], "reference_type": ref_doctype, "reference_name": ref_name}
	found = frappe.db.get_value("ToDo", same if once else {**same, "status": "Open"})
	if found:
		return found
	pats = [f"%{MARK}{order}|%"] if close is None else [f"%{MARK}{order}|{c}-->" for c in close]
	for pat in pats:
		for t in frappe.get_all("ToDo", filters={"description": ["like", pat], "status": "Open"}, pluck="name"):
			frappe.db.set_value("ToDo", t, "status", "Closed")
	td = frappe.get_doc({"doctype": "ToDo", "allocated_to": resolve_user(to), "description": f"{description}{key}", "reference_type": ref_doctype, "reference_name": ref_name,
		"date": add_days(nowdate(), int(days or 0)), "priority": "Medium", "role": to if frappe.db.exists("Role", to or "-") else None, "assigned_by": frappe.session.user})
	td.flags.ignore_permissions = True
	td.insert(ignore_permissions=True)
	notify(td.allocated_to, f"{stage}: {order}", f"{frappe.utils.strip_html_tags(description)}", ref_doctype, ref_name)
	return td.name


def notify(user, subject, text, ref_doctype, ref_name):
	"""In-app notification for the assignee (type Alert, which Frappe never emails). Never raises."""
	try:
		if not user or not frappe.db.exists("User", user):
			return
		n = frappe.get_doc({"doctype": "Notification Log", "for_user": user, "from_user": frappe.session.user, "type": "Alert", "subject": subject, "email_content": text,
			"document_type": ref_doctype, "document_name": ref_name})
		n.insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(title="Task hand-off notification failed")


def _approver_role(doctype, amount):
	"""Role of the Authority Matrix band of `doctype` that covers `amount` (None when no band applies)."""
	for r in frappe.get_all("Authority Matrix", filters={"doctype_name": doctype}, fields=["approver_role", "min_amount", "max_amount"], order_by="min_amount"):
		if flt(amount) >= flt(r.min_amount) and (not flt(r.max_amount) or flt(amount) <= flt(r.max_amount)):
			return r.approver_role


# ---------- helpers ----------
def _so_info(so):
	d = frappe.db.get_value("Sales Order", so, ["customer", "grand_total"], as_dict=1) or frappe._dict()
	adv = frappe.db.get_value("Billing Milestone", {"parent": so, "parenttype": "Sales Order", "milestone": "Advance"}, ["amount", "status"], as_dict=1)
	return d.get("customer") or "the client", d.get("grand_total"), adv


def _order_of_payment(pe):
	for r in pe.get("references") or []:
		if r.reference_doctype == "Sales Order":
			return r.reference_name
		if r.reference_doctype == "Sales Invoice":
			so = frappe.db.get_value("Sales Invoice Item", {"parent": r.reference_name}, "sales_order")
			if so:
				return so
	shed = pe.get("custom_shed")
	return frappe.db.get_value("Shed", shed, "sales_order") if shed else None


def _dispatched(shed):
	return frappe.db.exists("Stock Entry", {"custom_shed": shed, "docstatus": 1, "stock_entry_type": "Material Transfer"})


# ---------- hooks ----------
@safe
def on_so_submit(doc, method=None):
	"""Sales Order submitted -> Sales verifies the PO, the approver signs it off (if the matrix has a band), Billing raises the advance invoice."""
	cust, total, adv = _so_info(doc.name)
	assign("Sales Order", doc.name, S_PO, f"Client PO for {doc.name} ({cust}): verify it and attach a copy.", close=[], once=True)
	role = _approver_role("Sales Order", doc.get("grand_total"))
	if role:
		row = _row(S_APPR)
		assign("Sales Order", doc.name, S_APPR, f"Approve sales order {doc.name} for {cust} ({fmt_money(doc.get('grand_total'))}).", role_or_user=row.user or role, close=[], once=True)
	if not adv or adv.status == "Paid":
		return
	if adv.status == "Proforma Raised":
		return on_proforma_raised(doc.name)
	assign("Sales Order", doc.name, S1, f"PO and Sales Order {doc.name} for {cust} are approved. Now raise the advance invoice of {fmt_money(adv.amount)}.", close=[])


@safe
def on_proforma_raised(so, method=None):
	"""Advance invoice raised -> Sales sends it and follows up; Accounts confirms the payment. Call after the proforma is made (or from the daily job via sync_proformas)."""
	so = so.name if hasattr(so, "name") else so
	if any(frappe.db.exists("ToDo", {"description": ["like", f"%{MARK}{so}|{st}-->"]}) for st in LATER_THAN_PROFORMA):
		return  # the payment is already in: nothing to chase
	cust, total, adv = _so_info(so)
	amt = fmt_money(adv.amount) if adv else ""
	assign("Sales Order", so, S2, f"Advance invoice {amt} for {cust} ({so}) is raised. Send it to the client and follow up the payment.", close=[S1])
	assign("Sales Order", so, S_PAYC, f"Confirm payment received for the advance invoice {amt} of {cust} ({so}).", close=[], once=True)


@safe
def on_invoice_submit(doc, method=None):
	"""Advance Sales Invoice submitted -> same follow-up as a raised proforma."""
	m = doc.get("custom_milestone_row")
	if not m or frappe.db.get_value("Billing Milestone", m, "milestone") != "Advance":
		return
	so = next((i.sales_order for i in doc.items if i.sales_order), None)
	if so:
		on_proforma_raised(so)


@safe
def on_payment_entry_submit(doc, method=None):
	"""Payment received -> the approver signs it off and Operations plans material (only before the first dispatch)."""
	if doc.get("payment_type") != "Receive" or doc.get("party_type") != "Customer":
		return
	so = _order_of_payment(doc)
	if not so or frappe.db.get_value("Sales Order", so, "docstatus") != 1:
		return
	shed = frappe.db.get_value("Shed", {"sales_order": so}, "name")
	if shed and _dispatched(shed):
		return
	amt = fmt_money(doc.paid_amount)
	row = _row(S_PAYA)
	role = _approver_role("Payment Entry", doc.paid_amount) or row.role or "Accounts Manager"
	assign("Payment Entry", doc.name, S_PAYA, f"Approve payment receipt {amt} from {doc.party} ({doc.name}, order {so}).", role_or_user=row.user or role, order=so, close=[S1, S2, S_PAYC], once=True)
	where = f" (shed {shed})" if shed else ""
	assign("Sales Order", so, S3, f"Payment {amt} from {doc.party} received ({doc.name}). Plan material for {so}{where}.", order=so, close=[], once=True)


@safe
def on_todo_update(doc, method=None):
	"""Plan material task closed by its owner -> Operations dispatches the material."""
	if doc.status != "Closed" or not doc.description:
		return
	m = TAG.search(doc.description)
	if not m or m.group(2) not in (S3, OLD_S3):
		return
	so = m.group(1)
	if any(frappe.db.exists("ToDo", {"description": ["like", f"%{MARK}{so}|{st}-->"]}) for st in (S4, S5)):
		return
	cust = frappe.db.get_value("Sales Order", so, "customer") or "the client"
	shed = frappe.db.get_value("Shed", {"sales_order": so}, "name")
	where = f" (shed {shed})" if shed else ""
	assign("Sales Order", so, S_DISP, f"Material for {cust}, order {so}{where} is planned. Dispatch it to site.", order=so, close=[S3, OLD_S3], once=True)


@safe
def on_stock_entry_submit(doc, method=None):
	"""Material sent to the shed's site warehouse -> Operations confirms receipt and mobilises the crew."""
	shed = doc.get("custom_shed")
	if doc.get("stock_entry_type") != "Material Transfer" or not shed:
		return
	if not any((i.t_warehouse or "").startswith("Site ") for i in doc.items) and not (doc.get("to_warehouse") or "").startswith("Site "):
		return
	so, cust = frappe.db.get_value("Shed", shed, ["sales_order", "customer"])
	if not so:
		return
	assign("Stock Entry", doc.name, S4, f"Material {doc.name} for {cust} (shed {shed}, order {so}) has been sent to site. Confirm receipt and mobilise the crew.", order=so)


@safe
def on_handover_submit(doc, method=None):
	"""Handover Pack signed -> Billing starts monthly billing."""
	cust = doc.get("customer") or frappe.db.get_value("Sales Order", doc.sales_order, "customer")
	assign("Handover Pack", doc.name, S5, f"Handover for {cust} ({doc.sales_order}) is signed. Start monthly billing.", order=doc.sales_order)


@safe
def sync_proformas():
	"""Daily catch-up: orders whose advance invoice was raised by the schedule get their follow-up task."""
	for so in frappe.db.sql_list("select distinct parent from `tabBilling Milestone` where parenttype='Sales Order' and milestone='Advance' and status='Proforma Raised'"):
		if frappe.db.get_value("Sales Order", so, "docstatus") == 1 and not frappe.db.exists("ToDo", {"description": ["like", f"%{MARK}{so}|{S2}-->"]}):
			on_proforma_raised(so)


@safe
def remind_overdue():
	"""Daily: tell each assignee once a day about hand-off tasks that are past their due date."""
	today = nowdate()
	for t in frappe.get_all("ToDo", filters={"status": "Open", "date": ["<", today], "description": ["like", f"%{MARK}%"]}, fields=["name", "allocated_to", "description", "reference_type", "reference_name", "date"]):
		m = TAG.search(t.description or "")
		if not m or not t.allocated_to:
			continue
		order, stage = m.groups()
		subject = f"Overdue: {stage}: {order}"
		if frappe.db.exists("Notification Log", {"for_user": t.allocated_to, "subject": subject, "document_type": t.reference_type, "document_name": t.reference_name, "creation": [">=", today]}):
			continue
		late = frappe.utils.date_diff(today, t.date)
		notify(t.allocated_to, subject, f"{stage} for {order} was due on {t.date} ({late} day{'s' if late != 1 else ''} ago).", t.reference_type, t.reference_name)


# ---------- shared by the My Work / Team Work reports ----------
def client_of(ref_type, ref_name):
	"""The client behind any linked document (blank when there is none)."""
	try:
		if not ref_type or not ref_name:
			return ""
		if ref_type == "Payment Entry":
			return frappe.db.get_value(ref_type, ref_name, "party") or ""
		if ref_type == "Stock Entry":
			shed = frappe.db.get_value(ref_type, ref_name, "custom_shed")
			return (frappe.db.get_value("Shed", shed, "customer") if shed else "") or ""
		if frappe.get_meta(ref_type).has_field("customer"):
			return frappe.db.get_value(ref_type, ref_name, "customer") or ""
	except Exception:
		pass
	return ""


def task_state(due, today=None):
	"""(days delayed, chip text) for a task due on `due`."""
	from frappe.utils import date_diff, getdate
	today = today or nowdate()
	if not due:
		return 0, "On time"
	late = date_diff(getdate(today), getdate(due))
	if late > 0:
		return late, f"Delayed {late} day{'s' if late != 1 else ''}"
	return 0, "Due today" if late == 0 else "On time"
