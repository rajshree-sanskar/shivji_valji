import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Auction", "name", "Link", "Reverse Auction", 120], ["Client", "customer", "Link", "Customer", 170], ["Date", "auction_date", "Date"], ["Rounds", "rounds", "Int"], ["Our Final Bid", "our_bid", "Currency"], ["Final L1", "l1", "Currency"], ["Gap to L1 %", "gap", "Percent"], ["Result", "result", "Data"], ["Winner", "winner", "Data"], ["Floor", "floor", "Currency"], ["Decision", "decision", "Data"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	for a in frappe.get_all("Reverse Auction", fields=["name", "customer", "auction_date", "result", "winner", "floor_price", "bid_decision as decision", "final_l1_price"]):
		rd = frappe.get_all("Auction Round", filters={"parent": a.name}, fields=["our_bid", "l1_price"], order_by="round_no")
		ob = rd[-1].our_bid if rd else 0
		rows.append({**a, "rounds": len(rd), "our_bid": ob, "l1": a.final_l1_price or (rd[-1].l1_price if rd else 0), "gap": ((ob - (a.final_l1_price or 0)) / a.final_l1_price * 100) if a.final_l1_price else 0})
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
