import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Client", "customer", "Link", "Customer", 200], ["Industry", "industry", "Data", "", 130], ["Tier", "tier", "Data", "", 110], ["Live Sheds", "sheds", "Int"], ["Rent / month", "rent", "Currency"], ["Outstanding", "out", "Currency"], ["Margin %", "margin", "Percent"], ["Next Expiry (days)", "expiry", "Int"], ["Open Issues", "issues", "Int"], ["Score", "score", "Int"], ["Health", "health", "Data", "", 110]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for c in frappe.get_all("Customer", filters={"disabled": 0, "customer_group": "Legal Entity"}, fields=["name", "industry", "custom_account_tier"]):
		sh = frappe.get_all("Shed", filters={"customer": c.name, "status": ["in", ["Live", "Extension"]]}, fields=["monthly_revenue", "revenue_to_date", "cost_to_date", "days_to_end", "name"])
		if not sh:
			continue
		out = flt(frappe.db.sql("select sum(outstanding_amount) from `tabSales Invoice` where customer=%s and docstatus=1", c.name)[0][0])
		rev = sum(flt(s.revenue_to_date) for s in sh); cost = sum(flt(s.cost_to_date) for s in sh)
		mg = (rev - cost) / rev * 100 if rev else 0
		exp = min([s.days_to_end for s in sh if s.days_to_end is not None] or [999])
		iss = frappe.db.count("Site Issue", {"shed": ["in", [s.name for s in sh]], "status": ["!=", "Closed"]})
		rent = sum(flt(s.monthly_revenue) for s in sh)
		score = 100 - min(35, out / max(rent, 1) * 12) - (15 if exp < 30 else 5 if exp < 60 else 0) - min(20, iss * 5) + (5 if mg > 40 else 0)
		score = int(max(0, min(100, score)))
		rows.append({"customer": c.name, "industry": c.industry, "tier": c.custom_account_tier, "sheds": len(sh), "rent": rent, "out": out, "margin": mg, "expiry": exp if exp != 999 else 0, "issues": iss, "score": score, "health": "Green" if score >= 75 else "Amber" if score >= 50 else "Red", "rev": rev, "cost": cost, "exp_raw": exp})
	rows.sort(key=lambda r: r["score"])
	chart = {"data": {"labels": ["Green", "Amber", "Red"], "datasets": [{"name": "Clients", "values": [sum(1 for r in rows if r["health"] == k) for k in ("Green", "Amber", "Red")]}]}, "type": "donut", "colors": ["#27ae60", "#f7931e", "#c73a28"], "height": 280}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
