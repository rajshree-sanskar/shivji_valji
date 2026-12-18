import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Product", "product", "Link", "Item", 140], ["Name", "name", "Data", "", 180], ["Live Sheds", "n", "Int"], ["Area on Rent (sq ft)", "area", "Float"],
	["Contract Rate psf/mo", "rate", "Currency"], ["List Rate psf/mo", "list", "Currency"], ["Rate Realisation %", "real", "Percent"],
	["Sq ft-months Rented", "sqm", "Float"], ["Revenue Billed", "rev", "Currency"], ["Actual Yield psf/mo", "yld", "Currency"],
	["Cost to Date", "cost", "Currency"], ["Margin %", "margin", "Percent"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	today = getdate(nowdate())
	rows = []
	for p in frappe.db.sql("""select distinct s.product, i.item_name name from tabShed s join tabItem i on i.name=s.product
			where s.status in ('Live','Extension','Closed')""", as_dict=1):
		sheds = frappe.get_all("Shed", filters={"product": p.product, "status": ["in", ["Live", "Extension", "Closed"]]},
			fields=["status", "area_sqft", "monthly_rate_psf", "start_date", "end_date", "revenue_to_date", "cost_to_date"])
		live = [x for x in sheds if x.status in ("Live", "Extension")]
		area_all = sum(flt(x.area_sqft) for x in sheds)
		r = {"product": p.product, "name": p.name, "n": len(live), "area": sum(flt(x.area_sqft) for x in live),
			"rate": sum(flt(x.area_sqft) * flt(x.monthly_rate_psf) for x in sheds) / area_all if area_all else 0,
			"list": flt(frappe.db.get_value("Item Price", {"item_code": p.product, "selling": 1}, "price_list_rate")),
			"rev": sum(flt(x.revenue_to_date) for x in sheds), "cost": sum(flt(x.cost_to_date) for x in sheds)}
		# area x months actually on rent so far (start date to today, or to end date if closed)
		r["sqm"] = sum(flt(x.area_sqft) * max(date_diff(min(getdate(x.end_date or today), today), getdate(x.start_date)), 0) / 30.0 for x in sheds if x.start_date)
		r["real"] = r["rate"] / r["list"] * 100 if r["list"] else 0
		r["yld"] = r["rev"] / r["sqm"] if r["sqm"] else 0
		r["margin"] = (r["rev"] - r["cost"]) / r["rev"] * 100 if r["rev"] else 0
		rows.append(r)
	rows.sort(key=lambda r: -r["rev"])
	chart = {"data": {"labels": [r["name"][:22] for r in rows], "datasets": [{"name": "Revenue", "values": [flt(r["rev"]) for r in rows]}, {"name": "Cost", "values": [flt(r["cost"]) for r in rows]}]}, "type": "bar", "colors": ["#f7931e", "#5c636e"], "height": 300}
	return cols(SPEC), rows, None, chart, None


execute = beautify(execute)
