import frappe
from frappe.model.document import Document
from frappe.utils import date_diff, flt


class ShedClosureReview(Document):
	def validate(self):
		from shivji_valji.finance import shed_cost_summary
		s = shed_cost_summary(self.shed)
		sh = frappe.get_doc("Shed", self.shed)
		self.area_sqft = sh.area_sqft
		self.months_live = max(date_diff(sh.end_date, sh.start_date) / 30.0, 1)
		self.budget_cost, self.actual_cost, self.actual_revenue = s["budget"], s["cost"], s["revenue"]
		self.variance = flt(self.actual_cost) - flt(self.budget_cost)
		self.actual_cost_psf_pm = flt(self.actual_cost) / max(flt(self.area_sqft) * self.months_live, 1)
		self.margin_pct = (self.actual_revenue - self.actual_cost) / self.actual_revenue * 100 if self.actual_revenue else 0

	def on_submit(self):
		frappe.get_doc({"doctype": "Costing Benchmark", "product": self.product, "plant": frappe.db.get_value("Shed", self.shed, "plant"), "source_shed": self.shed,
			"area_sqft": self.area_sqft, "actual_cost_psf_pm": self.actual_cost_psf_pm, "margin_pct": self.margin_pct}).insert(ignore_permissions=True)
		self.db_set("fed_back", 1)
