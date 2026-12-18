import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Client", "customer", "Link", "Customer", 180], ["Plant", "plant", "Link", "Client Plant", 110], ["Plant Name", "pn", "Data", "", 180], ["Buys Today", "buys", "Data", "", 240], ["Could Buy", "could", "Data", "", 300], ["Opportunities Open", "opps", "Int"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	offer = frappe.get_all("Item", filters={"custom_tracking": "Rentable Shed Product"}, pluck="name")
	for p in frappe.get_all("Client Plant", fields=["name", "customer", "plant_name"]):
		have = set(frappe.get_all("Shed", filters={"plant": p.name}, pluck="product"))
		rows.append({"customer": p.customer, "plant": p.name, "pn": p.plant_name, "buys": ", ".join(sorted(have)) or "- nothing yet -", "could": ", ".join(sorted(set(offer) - have)[:5]),
			"opps": frappe.db.count("Opportunity", {"custom_plant": p.name, "status": ["in", ["Open", "Replied", "Quotation"]]})})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
