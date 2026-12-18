"""Cost benchmark by shed size band: what past shed projects actually cost, per cost head, grouped by shed area.

Uses the same history rules as shivji_valji.cost_suggest (cost at completion = actual / progress; projects under 5% progress or
with no actual quantity are left out).
"""
import frappe
from frappe.utils import flt

from shivji_valji.cost_suggest import HEADS, band_stats
from shivji_valji.report_utils import beautify, cols

SPEC = [["Shed Size Band", "band", "Data", "", 170], ["Cost Head", "head", "Data", "", 120], ["Unit", "uom", "Data", "", 90], ["Projects", "n", "Int", "", 80],
	["Avg Qty per 1,000 sq ft", "qty_k", "Float", "", 140], ["Avg Rate", "rate", "Currency", "", 110], ["Lowest Rate", "rate_min", "Currency", "", 110], ["Highest Rate", "rate_max", "Currency", "", 110],
	["Avg Cost per sq ft", "psf", "Currency", "", 130], ["Lowest Cost per sq ft", "psf_min", "Currency", "", 140], ["Highest Cost per sq ft", "psf_max", "Currency", "", 140], ["Projects Counted", "projects", "Data", "", 240]]


@beautify
def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, bands = [], []
	for s in band_stats():
		if filters.cost_head and s["head"] != filters.cost_head:
			continue
		if s["band"] not in bands:
			bands.append(s["band"])
		rows.append({"band": s["band"], "head": s["head"], "uom": s["uom"], "n": s["n"], "qty_k": s["qty_k"]["avg"], "rate": s["rate"]["avg"], "rate_min": s["rate"]["min"], "rate_max": s["rate"]["max"],
			"psf": s["psf"]["avg"], "psf_min": s["psf"]["min"], "psf_max": s["psf"]["max"], "projects": ", ".join(s["projects"])})
	bands = [b for b in bands if any(r["n"] for r in rows if r["band"] == b)] or bands
	vals = [round(sum(flt(r["psf"]) for r in rows if r["band"] == b), 2) for b in bands]
	label = filters.cost_head or "All heads together"
	chart = {"data": {"labels": bands, "datasets": [{"name": f"Cost per sq ft: {label}", "values": vals}]}, "type": "bar", "colors": ["#f7931e"], "height": 280}
	counted = {p for r in rows for p in r["projects"].split(", ") if p}
	summary = [{"label": "Projects counted", "value": len(counted), "datatype": "Int"}]
	msg = "Cost per sq ft is each project's cost at completion divided by its shed area, averaged over the projects counted in the band. Bands with few projects are indicative only."
	return cols(SPEC), rows, msg, chart, summary
