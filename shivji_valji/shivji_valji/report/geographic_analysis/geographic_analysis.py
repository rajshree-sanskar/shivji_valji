import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Region (State)", "state", "Data", "", 160], ["Enquiries", "leads", "Int"], ["Quotes Won", "won", "Int"], ["Conversion %", "conv", "Percent"], ["Live / Past Sheds", "sheds", "Int"], ["Avg Margin %", "m", "Percent"], ["Avg Distance from Yard (km)", "dist", "Float"], ["Target Clusters", "clusters", "Data", "", 240]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	states = set(frappe.get_all("Client Plant", pluck="state")) | set(frappe.get_all("Lead", pluck="state")) | set(frappe.get_all("Target Cluster", pluck="state"))
	for st in sorted(x for x in states if x):
		leads = frappe.db.count("Lead", {"state": st})
		won = frappe.db.sql("select count(*) from tabQuotation q join `tabClient Plant` p on p.name=q.custom_plant where p.state=%s and q.status='Ordered'", st)[0][0]
		sh = frappe.db.sql("select count(*), avg(s.margin_pct) from tabShed s join `tabClient Plant` p on p.name=s.plant where p.state=%s", st)[0]
		dist = frappe.db.sql("select avg(distance_from_yard_km) from `tabClient Plant` where state=%s", st)[0][0]
		cl = ", ".join(frappe.get_all("Target Cluster", filters={"state": st}, pluck="cluster_name"))
		rows.append({"state": st, "leads": leads, "won": won, "conv": won / leads * 100 if leads else 0, "sheds": sh[0], "m": flt(sh[1]), "dist": flt(dist), "clusters": cl})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
