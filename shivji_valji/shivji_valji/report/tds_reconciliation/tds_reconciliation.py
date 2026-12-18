import frappe
from frappe.utils import add_months, date_diff, flt, getdate, nowdate

from shivji_valji.report_utils import beautify, cols

SPEC = [["Month", "month", "Data", "", 90], ["Supplier", "supplier", "Link", "Supplier", 200], ["PAN", "pan_flag", "Data", "", 100], ["Category", "category", "Link", "Tax Withholding Category", 210],
	["Section", "section", "Data", "", 90], ["Taxable Amount", "taxable", "Currency", "", 120], ["TDS Deducted", "deducted", "Currency", "", 120], ["TDS Paid", "paid", "Currency", "", 110],
	["Balance Payable", "balance", "Currency", "", 120], ["Due Date", "due", "Date", "", 100], ["Days Overdue", "overdue", "Int", "", 100], ["Status", "status", "Data", "", 90]]

NOTE = ("Assumed rules: deduction month = Purchase Invoice posting date; due date = 7th of the following month (30 April for March deductions); "
	"payments are Journal / Payment Entry debits on the TDS Payable account and are applied to the oldest deductions first, shared across suppliers in the same month in proportion to the TDS deducted; "
	"overdue is counted to today; PAN missing = no PAN on the Supplier (higher rate under section 206AA).")


def _due(month_start):
	m = getdate(month_start)
	return getdate(f"{m.year}-04-30") if m.month == 3 else getdate(add_months(m, 1).replace(day=7))


def execute(filters=None):
	f = frappe._dict(filters or {})
	company = f.company or frappe.defaults.get_user_default("Company") or frappe.db.get_value("Company", {}, "name")
	today = getdate(nowdate())
	abbr = frappe.db.get_value("Company", company, "abbr")
	acct = f"TDS Payable - {abbr}"

	ents = frappe.db.sql("""select p.supplier, e.tax_withholding_category cat, t.tds_section sec, date_format(p.posting_date, '%%Y-%%m-01') m,
			sum(e.taxable_amount) taxable, sum(e.withholding_amount) ded, s.pan
		from `tabTax Withholding Entry` e join `tabPurchase Invoice` p on p.name=e.parent and e.parenttype='Purchase Invoice'
		left join `tabTax Withholding Category` t on t.name=e.tax_withholding_category left join tabSupplier s on s.name=p.supplier
		where p.docstatus=1 and p.apply_tds=1 and p.company=%s and e.withholding_amount>0
		group by p.supplier, e.tax_withholding_category, t.tds_section, date_format(p.posting_date, '%%Y-%%m-01'), s.pan
		order by m, p.supplier""", company, as_dict=1)

	paid_total = flt(frappe.db.sql("""select sum(debit - credit) from `tabGL Entry` where account=%s and is_cancelled=0 and voucher_type in ('Journal Entry','Payment Entry')""", acct)[0][0])
	# apply payments to the oldest months first (all history, so earlier months absorb payments before the report window)
	month_ded = {}
	for e in ents:
		month_ded[e.m] = month_ded.get(e.m, 0) + flt(e.ded)
	month_paid, left = {}, paid_total
	for m in sorted(month_ded):
		month_paid[m] = min(left, month_ded[m]) if left > 0 else 0
		left -= month_paid[m]

	rows = []
	for e in ents:
		if f.from_date and getdate(e.m) < getdate(f.from_date).replace(day=1):
			continue
		if f.to_date and getdate(e.m) > getdate(f.to_date):
			continue
		if f.supplier and e.supplier != f.supplier:
			continue
		if f.section and f.section not in (e.cat, e.sec):
			continue
		paid = month_paid[e.m] * flt(e.ded) / month_ded[e.m] if month_ded[e.m] else 0
		bal = flt(e.ded) - paid
		due = _due(e.m)
		od = max(date_diff(today, due), 0) if bal > 0.5 else 0
		rows.append({"month": getdate(e.m).strftime("%b %Y"), "supplier": e.supplier, "pan_flag": "Missing" if not e.pan else "OK", "category": e.cat, "section": e.sec or "",
			"taxable": flt(e.taxable), "deducted": flt(e.ded), "paid": round(paid, 2), "balance": round(bal, 2), "due": due, "overdue": od,
			"status": "Paid" if bal <= 0.5 else "Overdue" if od else "Due", "m": e.m})

	ded = sum(r["deducted"] for r in rows); paid = sum(r["paid"] for r in rows); bal = sum(r["balance"] for r in rows)
	over = sum(r["balance"] for r in rows if r["status"] == "Overdue")
	months = sorted({r["m"] for r in rows})
	chart = {"data": {"labels": [getdate(m).strftime("%b %Y") for m in months], "datasets": [
		{"name": "Deducted", "values": [round(sum(r["deducted"] for r in rows if r["m"] == m)) for m in months]},
		{"name": "Paid", "values": [round(sum(r["paid"] for r in rows if r["m"] == m)) for m in months]}]}, "type": "bar", "colors": ["#8a8f98", "#f7931e"], "height": 260} if rows else None
	summary = [{"label": "TDS deducted", "value": ded, "datatype": "Currency"}, {"label": "TDS paid", "value": paid, "datatype": "Currency"},
		{"label": "Balance payable", "value": bal, "datatype": "Currency"}, {"label": "Overdue", "value": over, "datatype": "Currency", "indicator": "red" if over else "gray"}]
	msg = ""
	if left > 0.5:
		msg = f"Payments of {left:,.2f} exceed the TDS deducted so far."
	return cols(SPEC), rows, msg or None, chart, summary


execute = beautify(execute)
