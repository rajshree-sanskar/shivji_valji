import frappe
from frappe.model.document import Document
from frappe.utils import flt, getdate, nowdate


GANTT_COLOURS = {"Planned": "#8a8f98", "Mobilising": "#5c636e", "Live": "#27ae60", "Extension": "#f7931e", "Dismantling": "#c73a28", "Closed": "#c9ccd1"}


class Shed(Document):
	def validate(self):
		from shivji_valji.finance import shed_refresh_financials
		from shivji_valji.sales import shed_validate

		shed_validate(self)
		months = max((getdate(nowdate()) - getdate(self.start_date)).days / 30.0, 0)
		repair_cost = sum(flt(r.labour_cost) + flt(r.material_cost) for r in self.repairs)
		self.cost_to_date = flt(self.cost_to_date) or repair_cost
		shed_refresh_financials(self)
		revenue = flt(self.revenue_to_date) or self.monthly_revenue * months
		self.margin_pct = ((revenue - flt(self.cost_to_date)) / revenue * 100) if revenue else 0
		self.gantt_color = GANTT_COLOURS.get(self.status, "#5c636e")

	def after_insert(self):
		from shivji_valji.finance import shed_after_insert

		shed_after_insert(self)

	def on_update(self):
		from shivji_valji.billing import raise_billing_flag_from_repair

		raise_billing_flag_from_repair(self)
