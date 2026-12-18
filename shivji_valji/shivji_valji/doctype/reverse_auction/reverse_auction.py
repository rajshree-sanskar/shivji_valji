import frappe
from frappe.model.document import Document
from frappe.utils import flt


class ReverseAuction(Document):
	def validate(self):
		if self.rental_costing:
			rc = frappe.db.get_value("Rental Costing", self.rental_costing, ["floor_price_psf_pm", "target_price_psf_pm"], as_dict=1)
			self.floor_price, self.target_price = rc.floor_price_psf_pm, rc.target_price_psf_pm
		# learn from past auctions: average discount of L1 to target
		past = frappe.get_all("Reverse Auction", filters={"status": "Completed", "name": ["!=", self.name], "final_l1_price": [">", 0], "target_price": [">", 0]},
			fields=["final_l1_price", "target_price"])
		avg_disc = (sum(1 - p.final_l1_price / p.target_price for p in past) / len(past)) if past else 0.08
		if self.target_price:
			self.suggested_opening_bid = max(flt(self.floor_price), flt(self.target_price) * (1 - max(avg_disc, 0) / 2))
			self.brief_notes = (f"Avg L1 discount vs target in {len(past)} past auctions: {avg_disc*100:.1f}%. "
				f"Open at {self.suggested_opening_bid:.2f}; never go below floor {flt(self.floor_price):.2f}.")
			if not self.bid_decision:
				self.bid_decision = "Bid" if flt(self.floor_price) <= flt(self.target_price) * (1 - avg_disc) * 1.02 else "No Bid"
		for r in self.rounds:
			if self.floor_price and flt(r.our_bid) and flt(r.our_bid) < flt(self.floor_price):
				frappe.msgprint(f"Round {r.round_no}: bid {r.our_bid} is below floor {self.floor_price}", indicator="red", alert=True)
