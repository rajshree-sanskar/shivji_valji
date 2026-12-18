"""Delegation-of-authority matrix, exceptions, audit (R085-R088)."""
import frappe
from frappe.utils import add_days, flt, nowdate


def log_violation(doc, detail, role):
	try:
		frappe.get_doc({"doctype": "Authority Violation", "reference_doctype": doc.doctype, "reference_name": doc.name, "user": frappe.session.user, "amount": flt(doc.get("grand_total") or doc.get("paid_amount") or doc.get("total_debit")),
			"required_role": role, "detail": detail}).insert(ignore_permissions=True)
		frappe.db.commit()
	except Exception:
		pass


def enforce_authority(doc, method=None):
	"""On submit: the submitter must hold the approver role of the matrix band that covers the amount."""
	if frappe.session.user == "Administrator":
		return
	rules = frappe.get_all("Authority Matrix", filters={"doctype_name": doc.doctype, "enforce": 1}, fields=["name", "subject", "amount_field", "min_amount", "max_amount", "approver_role", "escalation_role"])
	roles = set(frappe.get_roles())
	for r in rules:
		amt = flt(doc.get(r.amount_field or "grand_total"))
		if amt >= flt(r.min_amount) and (not flt(r.max_amount) or amt <= flt(r.max_amount)):
			if r.approver_role not in roles and (not r.escalation_role or r.escalation_role not in roles):
				log_violation(doc, f"{r.subject}: {frappe.utils.fmt_money(amt)} needs {r.approver_role} (matrix {r.name})", r.approver_role)
				frappe.throw(f"Delegation of authority: {r.subject} of {frappe.utils.fmt_money(amt)} must be approved by role '{r.approver_role}' ({r.name}).")


# ---------- exception rows used by reports ----------
def split_bill_rows():
	st = frappe.get_cached_doc("Shivji Valji Settings")
	lim, win = flt(st.po_required_above), int(st.split_bill_window_days or 7)
	bills = frappe.get_all("Purchase Invoice", filters={"docstatus": 1, "is_return": 0}, fields=["name", "supplier", "posting_date", "grand_total"], order_by="supplier, posting_date")
	out, i = [], 0
	for b in bills:
		grp = [x for x in bills if x.supplier == b.supplier and 0 <= (x.posting_date - b.posting_date).days <= win and x.grand_total < lim]
		if len(grp) > 1 and sum(x.grand_total for x in grp) > lim and grp[0].name == b.name:
			out.append({"supplier": b.supplier, "bills": ", ".join(x.name for x in grp), "count": len(grp), "total": sum(x.grand_total for x in grp), "limit": lim, "window_days": win})
	return out


def bank_detail_changes():
	return frappe.db.sql("""select v.docname bank_account, v.creation changed_on, v.owner changed_by, v.data from `tabVersion` v where v.ref_doctype='Bank Account' and v.data like '%%bank_account_no%%' order by v.creation desc""", as_dict=1)
