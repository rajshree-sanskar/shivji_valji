"""Cost suggestions from past projects, grouped by shed size band.

History = every shed project (Project with a shed) that has cost lines. For each cost line we take the actuals tagged to
the project (see projects.py) and project them to the end of the job:

    Quantity at completion = Actual Qty / progress        (progress = days elapsed / planned days)
    Amount at completion   = Actual Amount / progress     (the same figure as the line's Forecast)
    Rate                   = Actual Amount / Actual Qty   (does not depend on progress)

so a project that is 20% through and one that is 80% through are compared on the same footing. Lines are left out when
progress is below MIN_PROGRESS % (a forecast from the first few days is mostly noise), or when the line has no actual
quantity or amount yet. Each included line is then normalised by the shed area:

    Qty per 1,000 sq ft = Quantity at completion / (area / 1,000)
    Cost per sq ft      = Amount at completion / area

A shed falls in the band whose From Area <= area < Up to Area (Cost Band Settings). When a band has fewer than MIN_N
projects for a head, the nearest band with enough projects is used, and if there is none, all bands together; the result
says so. The projects counted are always reported (n), never hidden.
"""
import frappe
from frappe import _
from frappe.utils import date_diff, flt

HEADS = ["Labour", "Transport", "Material", "Equipment Hire", "Site Expenses"]
UNITS = {"Labour": "Man-days", "Transport": "Trips", "Material": "Nos", "Equipment Hire": "Hire bills", "Site Expenses": "Claims"}
MIN_PROGRESS = 5.0  # percent
MIN_N = 2
DEFAULT_BANDS = [(0, 10000), (10000, 20000), (20000, 50000), (50000, 0)]

# Rental Costing job-cost field -> project cost head it is estimated from
COSTING_MAP = {"mob_demob": "Equipment Hire", "labour": "Labour", "transport": "Transport", "consumables": "Material", "site_overhead_monthly": "Site Expenses"}
COSTING_LABEL = {"mob_demob": "Mobilisation and demobilisation", "labour": "Labour", "transport": "Transport", "consumables": "Consumables", "site_overhead_monthly": "Site overhead per month"}


def _label(lo, hi):
	lo, hi = flt(lo), flt(hi)
	if not hi:
		return f"{lo:,.0f} sq ft and above" if lo else "All sizes"
	return f"Up to {hi:,.0f} sq ft" if not lo else f"{lo:,.0f} to {hi:,.0f} sq ft"


def _span(lo, hi):
	"""Wording for 'with a shed area of ...'."""
	lo, hi = flt(lo), flt(hi)
	if not hi:
		return f"{lo:,.0f} sq ft and above" if lo else "any size"
	return f"up to {hi:,.0f} sq ft" if not lo else f"{lo:,.0f} to {hi:,.0f} sq ft"


def _bands():
	rows = []
	try:
		rows = frappe.get_all("Cost Band", filters={"parent": "Cost Band Settings", "parenttype": "Cost Band Settings"}, fields=["from_area", "to_area", "label"], order_by="from_area asc")
	except Exception:
		pass
	if not rows:
		rows = [frappe._dict(from_area=a, to_area=b, label=None) for a, b in DEFAULT_BANDS]
	return [{"i": i, "lo": flt(r.from_area), "hi": flt(r.to_area), "label": r.label or _label(r.from_area, r.to_area)} for i, r in enumerate(rows)]


def _band_of(area, bands):
	for b in bands:
		if flt(area) >= b["lo"] and (not b["hi"] or flt(area) < b["hi"]):
			return b
	return bands[-1] if bands else None


def _history(exclude=None):
	"""One record per usable project cost line (see module docstring for the rules)."""
	rows = frappe.db.sql("""select p.name project, p.custom_shed shed, p.custom_progress_pct prog, p.expected_start_date sd, p.expected_end_date ed,
			s.area_sqft area, l.cost_head head, l.actual_qty aq, l.actual_amount aa
		from tabProject p join `tabProject Cost Line` l on l.parent=p.name and l.parenttype='Project'
		join tabShed s on s.name=p.custom_shed
		where ifnull(p.custom_shed,'')!='' and s.area_sqft>0 and p.custom_progress_pct>=%s and l.actual_qty>0 and l.actual_amount>0""", MIN_PROGRESS, as_dict=1)
	bands = _bands()
	out = []
	for r in rows:
		if exclude and r.project == exclude:
			continue
		p = flt(r.prog) / 100.0
		months = max(date_diff(r.ed, r.sd), 1) / 30.4375 if r.sd and r.ed else 0
		qty, amt = flt(r.aq) / p, flt(r.aa) / p
		b = _band_of(r.area, bands)
		out.append({"project": r.project, "head": r.head, "area": flt(r.area), "progress": flt(r.prog), "band": b["i"], "months": months,
			"qty_k": qty / (flt(r.area) / 1000.0), "rate": flt(r.aa) / flt(r.aq), "psf": amt / flt(r.area),
			"psf_pm": amt / flt(r.area) / months if months else 0})
	return out


def _agg(rows, key):
	v = [r[key] for r in rows if r[key] or key != "psf_pm"]
	return {"avg": sum(v) / len(v) if v else 0, "min": min(v) if v else 0, "max": max(v) if v else 0}


def _stats(rows):
	return {"n": len(rows), "qty_k": _agg(rows, "qty_k"), "rate": _agg(rows, "rate"), "psf": _agg(rows, "psf"), "psf_pm": _agg(rows, "psf_pm")}


def _pick(hist, head, band_i, bands):
	"""Rows for a head in a band, falling back to the nearest band with enough projects, then to all bands."""
	mine = [r for r in hist if r["head"] == head]
	own = [r for r in mine if r["band"] == band_i]
	if len(own) >= MIN_N:
		return own, bands[band_i]["label"], ""
	for b in sorted(bands, key=lambda b: (abs(b["i"] - band_i), b["i"])):
		rows = [r for r in mine if r["band"] == b["i"]]
		if b["i"] != band_i and len(rows) >= MIN_N:
			return rows, b["label"], _("Only {0} past project(s) in {1}; used {2} instead.").format(len(own), bands[band_i]["label"], b["label"])
	if mine:
		return mine, _("All sizes"), _("Only {0} past project(s) in {1}; used all sizes together.").format(len(own), bands[band_i]["label"])
	return [], bands[band_i]["label"], _("No past projects with usable actuals yet.")


@frappe.whitelist()
def get_bands():
	return _bands()


@frappe.whitelist()
def band_stats():
	"""Band x cost head statistics for the Cost Benchmark by Area Band report."""
	hist = _history()
	out = []
	for b in _bands():
		for h in HEADS:
			rows = [r for r in hist if r["band"] == b["i"] and r["head"] == h]
			s = _stats(rows)
			s.update({"band": b["label"], "band_i": b["i"], "head": h, "uom": UNITS[h], "projects": sorted({r["project"] for r in rows})})
			out.append(s)
	return out


def _range_text(rows):
	a = [r["area"] for r in rows]
	return f"{min(a):,.0f} to {max(a):,.0f} sq ft" if a else ""


@frappe.whitelist()
def suggest_for_project(project):
	frappe.has_permission("Project", "read", project, throw=True)
	doc = frappe.get_doc("Project", project)
	shed = doc.get("custom_shed")
	area = flt(frappe.db.get_value("Shed", shed, "area_sqft")) if shed else 0
	if not area:
		return {"ok": 0, "message": _("This project has no shed with an area yet, so there is nothing to compare against."), "heads": []}
	bands = _bands()
	band = _band_of(area, bands)
	hist = _history(exclude=project)
	est = {l.cost_head: l for l in doc.get("custom_cost_lines") or []}
	heads, used, notes = [], set(), []
	for h in (list(est) or HEADS):
		rows, blabel, note = _pick(hist, h, band["i"], bands)
		l = est.get(h)
		cur = {"qty": flt(l.est_qty), "rate": flt(l.est_rate), "amount": flt(l.est_qty) * flt(l.est_rate)} if l else {"qty": 0, "rate": 0, "amount": 0}
		d = {"head": h, "uom": UNITS[h], "n": len(rows), "band": blabel, "note": note, "estimate": cur, "area_range": _range_text(rows), "has_line": 1 if l else 0}
		if rows:
			s = _stats(rows)
			qty = round(s["qty_k"]["avg"] * area / 1000.0, 2)
			rate = round(s["rate"]["avg"], 2)
			amt = qty * rate
			d.update({"qty_k": s["qty_k"], "rate": s["rate"], "psf": s["psf"], "suggested": {"qty": qty, "rate": rate, "amount": amt},
				"diff_pct": (amt - cur["amount"]) / cur["amount"] * 100 if cur["amount"] else None, "projects": sorted({r["project"] for r in rows})})
			used.update(r["project"] for r in rows)
			if note:
				notes.append(f"{h}: {note}")
		heads.append(d)
	msg = _("Based on {0} past project(s) with a shed area of {1}.").format(len(used), _span(band["lo"], band["hi"]))
	if any(d["note"] for d in heads):
		msg += " " + _("Where a size band had too few projects, the nearest band was used (shown per row).")
	return {"ok": 1, "area": area, "band": band["label"], "band_lo": band["lo"], "band_hi": band["hi"], "projects": len(used), "message": msg, "heads": heads, "min_n": MIN_N}


@frappe.whitelist()
def suggest_for_costing(area_sqft, product=None, months=None):
	"""Suggested job-cost inputs for a Rental Costing from past projects in the same size band.

	One-off heads: cost per sq ft x area. Site overhead: monthly cost per sq ft x area (per month), because it runs for as
	long as the shed is on site. Product is not used to filter: with this few projects a per-product split would leave
	almost no sample, so the size band is the only grouping.
	"""
	area = flt(area_sqft)
	if area <= 0:
		return {"ok": 0, "message": _("Enter the shed area first."), "fields": {}}
	months = flt(months)
	bands = _bands()
	band = _band_of(area, bands)
	hist = _history()
	fields, used = {}, set()
	for fn, h in COSTING_MAP.items():
		rows, blabel, note = _pick(hist, h, band["i"], bands)
		d = {"head": h, "label": COSTING_LABEL[fn], "n": len(rows), "band": blabel, "note": note, "area_range": _range_text(rows), "value": 0}
		if rows:
			key = "psf_pm" if fn == "site_overhead_monthly" else "psf"
			s = _stats([r for r in rows if r[key]] or rows)
			d.update({"per_sqft": s[key], "value": round(s[key]["avg"] * area), "projects": sorted({r["project"] for r in rows})})
			used.update(r["project"] for r in rows)
		fields[fn] = d
	so = fields["site_overhead_monthly"]["value"]
	return {"ok": 1, "area": area, "band": band["label"], "projects": len(used), "months": months, "fields": fields, "site_overhead_total": so * months if months else 0,
		"message": _("Based on {0} past project(s) with a shed area of {1}.").format(len(used), _span(band["lo"], band["hi"]))}


@frappe.whitelist()
def apply_to_project(project, heads):
	"""Write the suggested qty and rate onto the project's cost lines for the chosen heads (adds a line if the head is missing)."""
	frappe.has_permission("Project", "write", project, throw=True)
	if isinstance(heads, str):
		heads = frappe.parse_json(heads)
	res = suggest_for_project(project)
	if not res.get("ok"):
		frappe.throw(res["message"])
	doc = frappe.get_doc("Project", project)
	done = []
	for d in res["heads"]:
		if d["head"] not in heads or "suggested" not in d:
			continue
		line = next((l for l in doc.custom_cost_lines if l.cost_head == d["head"]), None) or doc.append("custom_cost_lines", {"cost_head": d["head"], "uom": d["uom"]})
		line.est_qty, line.est_rate = d["suggested"]["qty"], d["suggested"]["rate"]
		done.append(d["head"])
	doc.save()
	return {"updated": done}
