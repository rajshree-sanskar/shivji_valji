import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Shed", "shed", "Link", "Shed", 110], ["Client", "customer", "Link", "Customer", 170], ["Open Issues", "open", "Int"], ["Critical", "crit", "Int"], ["Checks Done", "checks", "Int"], ["Not-OK Rate %", "fail", "Percent"], ["Site Visits (30d)", "visits", "Int"], ["Score (0-100)", "score", "Int"], ["Rating", "rating", "Data", "", 130]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for s in frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["name", "customer"]):
		iss = frappe.db.sql("select sum(status!='Closed'), sum(status!='Closed' and severity='Critical') from `tabSite Issue` where shed=%s", s.name)[0]
		ck = frappe.db.sql("select count(*), sum(r.result='Not OK') from `tabSite Checklist Result` r join `tabSite Checklist` c on c.name=r.parent where c.shed=%s and r.result in ('OK','Not OK')", s.name)[0]
		vis = frappe.db.count("Site Visit Log", {"shed": s.name, "check_in": [">=", add_days(nowdate(), -30)]})
		fail = flt(ck[1]) / flt(ck[0]) * 100 if ck[0] else 0
		score = max(0, int(100 - 15 * flt(iss[1]) - 5 * (flt(iss[0]) - flt(iss[1])) - fail * .8 + min(vis, 5)))
		rows.append({"shed": s.name, "customer": s.customer, "open": int(iss[0] or 0), "crit": int(iss[1] or 0), "checks": int(ck[0] or 0), "fail": fail, "visits": vis, "score": min(score, 100), "rating": "Safe" if score >= 80 else "Needs attention" if score >= 60 else "High risk", "not_ok": int(ck[1] or 0)})
	rows.sort(key=lambda r: r["score"])
	chart = {"data": {"labels": ["Safe", "Needs attention", "High risk"], "datasets": [{"name": "Sheds", "values": [sum(1 for r in rows if r["rating"] == k) for k in ("Safe", "Needs attention", "High risk")]}]}, "type": "donut", "colors": ["#27ae60", "#f7931e", "#c73a28"], "height": 280}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
