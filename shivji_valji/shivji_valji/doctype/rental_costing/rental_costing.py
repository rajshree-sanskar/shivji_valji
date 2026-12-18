import frappe
from frappe.model.document import Document
from frappe.utils import add_days, add_months, flt, nowdate


class RentalCosting(Document):
	def validate(self):
		cost = flt(self.purchase_cost_psf)
		life = flt(self.life_months) or 1
		area = flt(self.area_sqft) or 1
		months = flt(self.period_months) or 1
		util = (flt(self.utilisation_pct) or 100) / 100
		dep = cost / life
		refurb = cost * flt(self.refurb_pct) / 100 / life
		loss = cost * flt(self.loss_pct) / 100 / life
		money = cost * flt(self.cost_of_money_pct) / 100 / 12
		self.material_cost_psf_pm = (dep + refurb + loss + money) / util
		one_time = flt(self.mob_demob) + flt(self.labour) + flt(self.transport) + flt(self.consumables)
		self.full_cost_psf_pm = self.material_cost_psf_pm + one_time / (area * months) + flt(self.site_overhead_monthly) / area
		self.floor_price_psf_pm = self.full_cost_psf_pm * (1 + flt(self.floor_margin_pct) / 100)
		self.target_price_psf_pm = self.full_cost_psf_pm * (1 + flt(self.target_margin_pct) / 100)
		self.contract_value_target = self.target_price_psf_pm * area * months
		self.contract_value_per_sqft = self.target_price_psf_pm * months
		q = flt(self.quoted_rate_psf_pm)
		if not q:
			self.pricing_status = ""
		elif q >= self.target_price_psf_pm:
			self.pricing_status = "At / Above Target"
		elif q >= self.floor_price_psf_pm:
			self.pricing_status = "Below Target - Manager Approval"
		else:
			self.pricing_status = "Below Floor - Director Approval"
		if self.pricing_status.startswith("Below") and not self.deviation_reason:
			frappe.throw("Reason for deviation is mandatory when quoting below target")
		self.build_cash_schedule(q or self.target_price_psf_pm, area, months)
		bm = frappe.get_all("Costing Benchmark", filters={"product": self.product}, fields=["actual_cost_psf_pm", "margin_pct"], limit=20)
		self.benchmark_note = (f"{len(bm)} closed shed(s): actual cost avg {sum(flt(b.actual_cost_psf_pm) for b in bm)/len(bm):.2f}/sq ft/month vs model {self.full_cost_psf_pm:.2f}" if bm else "")

	def on_update(self):
		from shivji_valji.sales import sync_quotations
		sync_quotations(self)

	def build_cash_schedule(self, rate, area, months):
		total = rate * area * months
		adv = total * flt(self.advance_pct) / 100
		rest = (total - adv) / months
		mr = flt(self.cost_of_money_pct) / 100 / 12
		start = nowdate()
		self.set("cash_schedule", [])
		cum = npv = 0
		rows = [(0, add_days(start, 0), adv)] if adv else []
		rows += [(m, add_days(add_months(start, m), flt(self.payment_days)), rest) for m in range(1, int(months) + 1)]
		for m, d, amt in rows:
			cum += amt
			disc = amt / ((1 + mr) ** (m + flt(self.payment_days) / 30 if m else 0))
			npv += disc
			self.append("cash_schedule", {"month_no": m, "receipt_date": d, "amount": amt, "cumulative": cum, "discounted": disc})
		self.npv_contract_value = npv
