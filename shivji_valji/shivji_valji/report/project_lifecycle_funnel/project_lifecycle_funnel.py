import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols, beautify, PALETTE

SPEC = [["Stage", "stage", "Data", "", 220], ["Count", "n", "Int"], ["Conversion from Previous %", "conv", "Percent"], ["Value", "val", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	q = frappe.db.sql("select count(*), coalesce(sum(base_grand_total),0) from tabQuotation where docstatus=1")[0]
	so = frappe.db.sql("select count(*), coalesce(sum(base_grand_total),0) from `tabSales Order` where docstatus=1")[0]
	fin = frappe.db.sql("select count(*), coalesce(sum(base_grand_total),0) from `tabSales Order` where docstatus=1 and custom_po_stage in ('Final PO','Mutually Approved','Amended')")[0]
	steps = [("1. Enquiries", frappe.db.count("Lead"), 0), ("2. Quotations issued", q[0], q[1]), ("3. Purchase orders received", so[0], so[1]), ("4. PO finalised / mutually approved", fin[0], fin[1]),
		("5. Handover pack signed off", frappe.db.count("Handover Pack", {"signoff_done": 1}), 0), ("6. Sheds live / extended", frappe.db.count("Shed", {"status": ["in", ["Live", "Extension"]]}), 0),
		("7. Dismantling in progress", frappe.db.count("Dismantling Plan", {"status": ["in", ["Planned", "In Progress", "Material Returned"]]}), 0), ("8. Closed with reconciliation", frappe.db.count("Shed", {"status": "Closed"}), 0)]
	prev = None
	for s, n, v in steps:
		rows.append({"stage": s, "n": n, "conv": (n / prev * 100) if prev else 100, "val": v, "prev": prev}); prev = n or prev
	chart = {"data": {"labels": [r["stage"][3:] for r in rows], "datasets": [{"name": "Count", "values": [r["n"] for r in rows]}]}, "type": "bar", "colors": ["#c73a28"], "height": 320, "barOptions": {"spaceRatio": 0.3}}
	return cols(SPEC), rows, None, chart, summary


execute = beautify(execute)
