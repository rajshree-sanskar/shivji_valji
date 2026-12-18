import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Metric", "metric", "Data", "", 260], ["Value", "value", "Data", "", 180]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	live = frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["name", "days_to_end", "monthly_revenue", "decision", "status"])
	ended = frappe.get_all("Shed", filters={"status": ["in", ["Closed", "Extension", "Dismantling"]]}, fields=["status", "extensions", "original_shed"])
	ext = frappe.db.count("Shed Extension", {"docstatus": 1, "decision": ["in", ["Extend", "Rollover (new PO)"]]})
	dis = frappe.db.count("Shed Extension", {"docstatus": 1, "decision": "Dismantle"})
	risk = sum(flt(s.monthly_revenue) for s in live if s.days_to_end is not None and s.days_to_end <= 60)
	overdue = [s for s in live if s.days_to_end is not None and s.days_to_end <= 30 and not s.decision]
	rows = [{"metric": "Live / extended sheds", "value": len(live)}, {"metric": "Renewal rate (extend+rollover / all decisions)", "value": f"{ext / (ext + dis) * 100:.0f}%" if ext + dis else "n/a", "ext": ext, "dis": dis},
		{"metric": "Decisions taken (extend / rollover)", "value": ext}, {"metric": "Decisions taken (dismantle)", "value": dis},
		{"metric": "Overdue decisions (<=30 days left, none recorded)", "value": len(overdue)}, {"metric": "Monthly revenue at risk (ending in 60 days)", "value": frappe.utils.fmt_money(risk), "risk": risk},
		{"metric": "Annualised revenue at risk", "value": frappe.utils.fmt_money(risk * 12), "risk": risk}]
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
