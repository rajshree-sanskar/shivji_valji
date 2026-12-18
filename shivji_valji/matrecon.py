"""Material Reconciliation: build the per-material figures from submitted Stock Entries.

For a shed with site warehouse W (Shed.warehouse), the company's Transit warehouse T, Scrap and Loss warehouse S,
Damaged Material warehouse D and Lost Material warehouse L, every submitted Stock Entry row is classified:

  Dispatched to site   s_warehouse is a yard/store (not W, T, S, D, L) and t_warehouse is W (single step),
                       or t_warehouse is T on an entry tagged with this shed (first leg of a transit move)
  Received at site     t_warehouse is W (from anywhere except W itself)
  Returned from site   s_warehouse is W and t_warehouse is a yard/store or T
  Received in yard     s_warehouse is W and t_warehouse is a yard/store (single step),
                       or s_warehouse is T, t_warehouse is a yard/store, entry tagged with this shed
  Consumed             s_warehouse is W and t_warehouse is S (Scrap and Loss), or empty (issue / consume)
  Damaged              s_warehouse is W and t_warehouse is D (Damaged Material)
  Lost                 s_warehouse is W and t_warehouse is L (Lost Material)

Site -> Scrap and Loss stays "Consumed" (genuine use / scrapping); damage and loss are booked by moving the
material from the site warehouse to the Damaged Material / Lost Material warehouse.

Per line:  Balance at site = Issued - Returned - Consumed - Damaged - Lost
           (Issued = Dispatched from yard, Returned = Received in yard, so Balance = Variance =
            short in transit + short on return + material still physically at site).
Shortage in transit = dispatched - received at site; shortage on return = returned from site - received in yard.
"""
import frappe
from frappe import _
from frappe.utils import flt

TYPES = ("Dispatched to site", "Received at site", "Returned from site", "Received in yard", "Consumed", "Damaged", "Lost")

# movement type -> bucket key in fetch_movements
KEYS = {"Dispatched to site": "d", "Received at site": "r", "Returned from site": "sb", "Received in yard": "ry", "Consumed": "c", "Damaged": "dm", "Lost": "lo"}


def _wh(company):
	transit = frappe.db.get_value("Warehouse", {"company": company, "warehouse_type": "Transit", "is_group": 0}, "name")
	scrap = frappe.db.get_value("Warehouse", {"company": company, "name": ["like", "Scrap and Loss%"]}, "name")
	damaged = frappe.db.get_value("Warehouse", {"company": company, "name": ["like", "Damaged Material%"]}, "name")
	lost = frappe.db.get_value("Warehouse", {"company": company, "name": ["like", "Lost Material%"]}, "name")
	return transit, scrap, damaged, lost


def classify(row, W, T, S, shed, D=None, L=None):
	"""row: dict with s, t, shed (Stock Entry.custom_shed). Returns list of movement types for the row."""
	s, t, tagged = row.get("s"), row.get("t"), row.get("shed") == shed
	out = []
	special = {x for x in (T, S, D, L) if x}
	if t == W and s and s != W:
		out.append("Received at site")
		if s not in special:
			out.append("Dispatched to site")
	elif t == W and not s:
		out.append("Received at site")  # direct receipt into the site warehouse
	if t == T and tagged and s and s not in {W} | special:
		out.append("Dispatched to site")
	if s == W and t != W:
		if D and t == D:
			out.append("Damaged")
		elif L and t == L:
			out.append("Lost")
		elif not t or t == S:
			out.append("Consumed")
		else:
			out.append("Returned from site")
			if t != T:
				out.append("Received in yard")
	if s == T and tagged and t and t not in {W} | special and not _is_site(t):
		out.append("Received in yard")
	return out


def _is_site(wh):
	return bool(frappe.db.exists("Shed", {"warehouse": wh}))


@frappe.whitelist()
def fetch_movements(shed):
	"""Per-material figures and the movement trail for a shed. Read only; returns {lines, movements, warehouse}."""
	if not shed or not frappe.db.exists("Shed", shed):
		frappe.throw(_("Please choose a shed"))
	frappe.has_permission("Shed", "read", shed, throw=True)
	sh = frappe.db.get_value("Shed", shed, ["warehouse", "name"], as_dict=True)
	W = sh.warehouse
	if not W:
		return {"warehouse": None, "lines": [], "movements": []}
	company = frappe.db.get_value("Warehouse", W, "company")
	T, S, D, L = _wh(company)

	rows = frappe.db.sql(
		"""select se.name se, se.posting_date, se.posting_time, se.custom_shed shed, sd.idx, sd.item_code item,
			sd.transfer_qty qty, sd.s_warehouse s, sd.t_warehouse t, sd.basic_rate, sd.valuation_rate
		from `tabStock Entry` se join `tabStock Entry Detail` sd on sd.parent = se.name
		where se.docstatus = 1 and (sd.s_warehouse = %(W)s or sd.t_warehouse = %(W)s
			or ((sd.t_warehouse = %(T)s or sd.s_warehouse = %(T)s) and se.custom_shed = %(shed)s))
		order by se.posting_date, se.posting_time, se.creation, sd.idx""",
		{"W": W, "T": T or "", "shed": shed}, as_dict=True)

	items, moves = {}, []
	for r in rows:
		for mt in classify(r, W, T, S, shed, D, L):
			it = items.setdefault(r.item, {k: 0.0 for k in ("d", "r", "sb", "ry", "c", "dm", "lo")} | {"val": 0.0, "valq": 0.0, "dval": 0.0, "dq": 0.0})
			q = flt(r.qty)
			key = KEYS[mt]
			it[key] += q
			rate = flt(r.basic_rate) or flt(r.valuation_rate)
			if mt == "Received at site":
				it["val"] += rate * q; it["valq"] += q
			if mt == "Dispatched to site":
				it["dval"] += rate * q; it["dq"] += q
			moves.append({"item": r.item, "stock_entry": r.se, "posting_date": r.posting_date, "movement_type": mt, "qty": q,
				"from_warehouse": r.s, "to_warehouse": r.t})

	lines = []
	for item in sorted(items):
		it = items[item]
		rate = (it["val"] / it["valq"]) if it["valq"] else (it["dval"] / it["dq"]) if it["dq"] else 0
		if not rate:
			rate = flt(frappe.db.get_value("Bin", {"item_code": item, "warehouse": W}, "valuation_rate")) or flt(frappe.db.get_value("Item", item, "valuation_rate"))
		lines.append({
			"item": item, "dispatched_qty": it["d"], "received_at_site_qty": it["r"], "short_in_transit_qty": it["d"] - it["r"],
			"sent_back_qty": it["sb"], "received_in_yard_qty": it["ry"], "short_on_return_qty": it["sb"] - it["ry"],
			# decision: Issued = what the yard sent out; Returned = what the yard actually received back;
			# so that both shortages stay inside the balance (balance = issued - returned - consumed - damaged - lost).
			"issued_qty": it["d"], "returned_qty": it["ry"], "consumed_qty": it["c"],
			"damaged_qty": it["dm"], "lost_qty": it["lo"],
			"balance_qty": it["d"] - it["ry"] - it["c"] - it["dm"] - it["lo"], "rate": round(rate, 2)})
	moves.sort(key=lambda m: (str(m["posting_date"]), TYPES.index(m["movement_type"])))
	return {"warehouse": W, "lines": lines, "movements": moves}


def apply_fetch(doc):
	"""Fill a Material Reconciliation document (lines and movement trail) from stock movements. Keeps design qty by item."""
	res = fetch_movements(doc.shed)
	design = {l.item: l.design_qty for l in (doc.get("lines") or []) if l.design_qty}
	doc.set("lines", [])
	for l in res["lines"]:
		l = dict(l)
		if l["item"] in design:
			l["design_qty"] = design[l["item"]]
		doc.append("lines", l)
	doc.set("movements", [])
	for m in res["movements"]:
		doc.append("movements", m)
	return res
