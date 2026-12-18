import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Route", "route", "Data", "", 240], ["Vehicle Type", "vt", "Data"], ["Trips", "n", "Int"], ["Avg Rate", "avg", "Currency"], ["Min Rate", "mn", "Currency"], ["Max Rate", "mx", "Currency"], ["Best Transporter", "best", "Data", "", 160]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	agg = {}
	for t in frappe.get_all("Transport Trip", fields=["name", "from_location", "to_location", "vehicle_type", "selected_rate", "selected_transporter"]):
		k = (f"{t.from_location} → {t.to_location}", t.vehicle_type)
		a = agg.setdefault(k, {"rates": [], "by": {}})
		if t.selected_rate:
			a["rates"].append(flt(t.selected_rate)); a["by"].setdefault(t.selected_transporter, []).append(flt(t.selected_rate))
	for (route, vt), a in agg.items():
		if a["rates"]:
			best = min(a["by"].items(), key=lambda x: sum(x[1]) / len(x[1]))[0]
			rows.append({"route": route, "vt": vt, "n": len(a["rates"]), "avg": sum(a["rates"]) / len(a["rates"]), "mn": min(a["rates"]), "mx": max(a["rates"]), "best": best, "best_avg": sum(a["by"][best]) / len(a["by"][best]), "best_n": len(a["by"][best])})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
