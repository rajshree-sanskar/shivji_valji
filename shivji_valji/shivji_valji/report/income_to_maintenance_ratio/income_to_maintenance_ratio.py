import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Shed", "shed", "Link", "Shed", 110], ["Client", "customer", "Link", "Customer", 170], ["Product", "product", "Link", "Item", 120], ["Revenue Billed", "rev", "Currency"], ["Repairs", "rep", "Currency"], ["Upkeep", "upk", "Currency"], ["Maintenance Total", "maint", "Currency"], ["Income : Maintenance (x)", "ratio", "Float"], ["Verdict", "verdict", "Data", "", 170]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for s in frappe.get_all("Shed", fields=["name", "customer", "product", "revenue_to_date"]):
		rep_c = flt(frappe.db.sql("select sum(labour_cost+material_cost) from `tabShed Repair` where parent=%s", s.name)[0][0])
		upk = flt(frappe.db.sql("select sum(cost) from `tabMaterial Upkeep Entry` where shed=%s", s.name)[0][0])
		m = rep_c + upk
		ratio = flt(s.revenue_to_date) / m if m else 0
		rows.append({"shed": s.name, "customer": s.customer, "product": s.product, "rev": s.revenue_to_date, "rep": rep_c, "upk": upk, "maint": m, "ratio": round(ratio, 1), "verdict": "Excellent (>10x)" if ratio > 10 else "Healthy" if ratio > 5 else "Watch - high upkeep" if m else "No maintenance logged"})
	rows.sort(key=lambda r: -r["ratio"])
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
