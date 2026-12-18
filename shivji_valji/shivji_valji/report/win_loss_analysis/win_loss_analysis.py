import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Dimension", "dim", "Data", "", 200], ["Value", "val", "Data", "", 200], ["Won", "won", "Int"], ["Lost", "lost", "Int"], ["Open", "open", "Int"], ["Win Rate %", "rate", "Percent"], ["Won Value", "won_value", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	by = filters.by or "Product"
	q = frappe.db.sql("""select q.name, q.status, q.grand_total, qi.item_name product, c.industry segment, l.utm_source source, coalesce(t.name, c.territory) region
		from tabQuotation q left join `tabQuotation Item` qi on qi.parent=q.name and qi.idx=1 left join tabCustomer c on c.name=q.party_name and q.quotation_to='Customer'
		left join tabLead l on l.name=q.party_name and q.quotation_to='Lead' left join tabTerritory t on t.name=c.territory where q.docstatus=1""", as_dict=1)
	key = {"Product": "product", "Segment": "segment", "Source": "source", "Region": "region"}[by]
	agg = {}
	for r in q:
		a = agg.setdefault(r.get(key) or "Unknown", {"won": 0, "lost": 0, "open": 0, "won_value": 0})
		if r.status == "Ordered": a["won"] += 1; a["won_value"] += flt(r.grand_total)
		elif r.status == "Lost": a["lost"] += 1
		else: a["open"] += 1
	for k, a in agg.items():
		t = a["won"] + a["lost"]
		rows.append({"dim": by, "val": k, **a, "rate": a["won"] / t * 100 if t else 0})
	chart = {"data": {"labels": [r["val"] for r in rows], "datasets": [{"name": "Won", "values": [r["won"] for r in rows]}, {"name": "Lost", "values": [r["lost"] for r in rows]}]}, "type": "bar"}
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
