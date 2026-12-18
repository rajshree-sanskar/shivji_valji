import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, fmt_money


def band_label(lo, hi):
	lo, hi = flt(lo), flt(hi)
	if not hi:
		return f"{lo:,.0f} sq ft and above" if lo else "All sizes"
	return f"Up to {hi:,.0f} sq ft" if not lo else f"{lo:,.0f} to {hi:,.0f} sq ft"


class CostBandSettings(Document):
	def validate(self):
		rows = sorted(self.bands, key=lambda r: flt(r.from_area))
		prev_hi = 0
		for i, r in enumerate(rows):
			if flt(r.from_area) < 0:
				frappe.throw(_("Row {0}: From area cannot be negative").format(r.idx))
			if flt(r.to_area) and flt(r.to_area) <= flt(r.from_area):
				frappe.throw(_("Row {0}: To area must be larger than From area (leave it blank for no upper limit)").format(r.idx))
			if not flt(r.to_area) and i < len(rows) - 1:
				frappe.throw(_("Row {0}: only the largest band can have no upper limit").format(r.idx))
			if i and flt(r.from_area) < prev_hi:
				frappe.throw(_("Row {0}: this band overlaps the previous one").format(r.idx))
			prev_hi = flt(r.to_area)
			if not r.label:
				r.label = band_label(r.from_area, r.to_area)
		if not rows:
			frappe.throw(_("Add at least one band"))
