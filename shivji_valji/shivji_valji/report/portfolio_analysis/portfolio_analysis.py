import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Group", "grp", "Data", "", 200], ["Sheds", "n", "Int"], ["Area (sq ft)", "area", "Float"], ["Monthly Revenue", "rev", "Currency"], ["Avg Margin %", "m", "Percent"], ["Share of Revenue %", "share", "Percent"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	by = filters.by or "Vertical (Item Group)"
	sheds = frappe.db.sql("select s.name, s.area_sqft, s.monthly_revenue, s.margin_pct, i.item_group vertical, c.industry, s.customer client, p.state region, s.start_date from tabShed s left join tabItem i on i.name=s.product left join tabCustomer c on c.name=s.customer left join `tabClient Plant` p on p.name=s.plant", as_dict=1)
	def key(s):
		if by.startswith("Vertical"): return s.vertical
		if by.startswith("Size"): return "< 5,000 sq ft" if s.area_sqft < 5000 else "5,000-15,000" if s.area_sqft < 15000 else "15,000+"
		if by == "Industry": return s.industry
		if by == "Client": return s.client
		if by == "Region": return s.region
		return {1: "Q4 (Jan-Mar)", 2: "Q4 (Jan-Mar)", 3: "Q4 (Jan-Mar)", 4: "Q1 (Apr-Jun)", 5: "Q1 (Apr-Jun)", 6: "Q1 (Apr-Jun)", 7: "Q2 (Jul-Sep)", 8: "Q2 (Jul-Sep)", 9: "Q2 (Jul-Sep)"}.get(s.start_date.month, "Q3 (Oct-Dec)")
	agg = {}
	for s in sheds:
		a = agg.setdefault(key(s) or "-", {"n": 0, "area": 0, "rev": 0, "ms": []})
		a["n"] += 1; a["area"] += flt(s.area_sqft); a["rev"] += flt(s.monthly_revenue); a["ms"].append(flt(s.margin_pct))
	tot = sum(a["rev"] for a in agg.values()) or 1
	for k, a in sorted(agg.items(), key=lambda x: -x[1]["rev"]):
		rows.append({"grp": k, "n": a["n"], "area": a["area"], "rev": a["rev"], "m": sum(a["ms"]) / len(a["ms"]), "share": a["rev"] / tot * 100, "tot": tot})
	chart = {"data": {"labels": [r["grp"] for r in rows], "datasets": [{"name": "Monthly revenue", "values": [r["rev"] for r in rows]}]}, "type": "bar"}
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
