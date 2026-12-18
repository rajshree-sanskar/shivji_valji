import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Upcoming Work", "work", "Data", "", 240], ["Source", "src", "Data"], ["Area (sq ft)", "area", "Float"], ["Wanted Start", "want", "Date"], ["Crew-days Needed", "cd", "Float"], ["Material Available (sq ft equiv)", "mat", "Float"], ["Feasible Start", "feas", "Date"], ["Constraint", "why", "Data", "", 220]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	st = frappe.get_cached_doc("Shivji Valji Settings")
	cap = flt(st.crew_capacity_sqft_per_day) or 1500
	crews = frappe.db.count("Employee", {"status": "Active", "custom_skill_level": "Supervisor"}) or 1
	free = []  # sheds ending -> material released
	for s in frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["end_date", "area_sqft"]):
		free.append((getdate(s.end_date), flt(s.area_sqft)))
	yard = flt(frappe.db.sql("select sum(actual_qty) from tabBin where warehouse like 'Yard%%'")[0][0]) * 10
	work = []
	for l in frappe.get_all("Lead", filters={"status": ["in", ["Lead", "Open", "Replied", "Opportunity"]]}, fields=["company_name", "custom_area_sqft"]):
		work.append((l.company_name, "Lead", flt(l.custom_area_sqft), add_days(nowdate(), 14)))
	for o in frappe.get_all("Sales Order", filters={"docstatus": 1, "custom_handover_signed": 0}, fields=["name", "customer", "custom_contract_start"]):
		area = flt(frappe.db.get_value("Sales Order Item", {"parent": o.name}, "qty")) / 6
		work.append((f"{o.customer} ({o.name})", "Sales Order", area, getdate(o.custom_contract_start or add_days(nowdate(), 7))))
	for w, src, area, want in work:
		days = area / (cap * crews)
		released = yard + sum(a for d, a in free if d <= getdate(want))
		feas, why = getdate(want), "OK"
		if released < area:
			later = sorted(d for d, a in free if d > getdate(want))
			acc = released
			for d, a in sorted(free):
				if d > getdate(want):
					acc += a
					if acc >= area: feas = d; why = "Waiting for material to come free"; break
			else:
				why = "Material shortfall - procure / refurbish"
		if days > 30: why += "; crew-limited peak"
		rows.append({"work": w, "src": src, "area": area, "want": want, "cd": round(days, 1), "mat": released, "feas": feas, "why": why, "cap": cap, "crews": crews, "yard": yard, "days_raw": days})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
