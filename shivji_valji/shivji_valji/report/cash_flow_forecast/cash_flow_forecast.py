import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Month", "month", "Data"], ["Collections - Invoiced", "inv", "Currency"], ["Collections - Upcoming Milestones", "ms", "Currency"], ["Renewal / New Business", "new", "Currency"], ["Overheads", "oh", "Currency"], ["Net Cash", "net", "Currency"], ["Cumulative", "cum", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	sc = frappe.db.get_value("Forecast Scenario", filters.scenario, ["collection_delay_days", "renewal_rate_pct", "new_business_sqft_per_month", "new_business_rate", "monthly_overheads"], as_dict=1) if filters.scenario else frappe._dict(collection_delay_days=0, renewal_rate_pct=70, new_business_sqft_per_month=0, new_business_rate=0, monthly_overheads=0)
	delay = int(sc.collection_delay_days or 0)
	buckets = {}
	ren, nb, cnt = {}, {}, {}
	def mk(d): return getdate(d).strftime("%Y-%m")
	for si in frappe.get_all("Sales Invoice", filters={"docstatus": 1, "outstanding_amount": [">", 0]}, fields=["outstanding_amount", "due_date"]):
		buckets.setdefault(mk(add_days(max(getdate(si.due_date), getdate(nowdate())), delay)), {"inv": 0, "ms": 0, "new": 0})["inv"] += flt(si.outstanding_amount)
		k_ = mk(add_days(max(getdate(si.due_date), getdate(nowdate())), delay)); cnt.setdefault(k_, [0, 0, 0])[0] += 1
	for m in frappe.db.sql("select m.amount, coalesce(m.due_date, so.custom_contract_end) d from `tabBilling Milestone` m join `tabSales Order` so on so.name=m.parent where m.invoiced=0 and so.docstatus=1", as_dict=1):
		if m.d: buckets.setdefault(mk(add_days(max(getdate(m.d), getdate(nowdate())), 30 + delay)), {"inv": 0, "ms": 0, "new": 0})["ms"] += flt(m.amount); cnt.setdefault(mk(add_days(max(getdate(m.d), getdate(nowdate())), 30 + delay)), [0, 0, 0])[1] += 1
	for s in frappe.get_all("Shed", filters={"status": ["in", ["Live", "Extension"]]}, fields=["monthly_revenue", "end_date"]):
		for k in range(1, 7):
			d = add_months(nowdate(), k)
			if getdate(s.end_date) < getdate(d):
				buckets.setdefault(mk(add_days(d, 30 + delay)), {"inv": 0, "ms": 0, "new": 0})["new"] += flt(s.monthly_revenue) * flt(sc.renewal_rate_pct) / 100
				k_ = mk(add_days(d, 30 + delay)); ren[k_] = ren.get(k_, 0) + flt(s.monthly_revenue) * flt(sc.renewal_rate_pct) / 100; cnt.setdefault(k_, [0, 0, 0])[2] += 1
	for k in range(1, 7):
		buckets.setdefault(mk(add_months(nowdate(), k)), {"inv": 0, "ms": 0, "new": 0})["new"] += flt(sc.new_business_sqft_per_month) * flt(sc.new_business_rate) * k * 0.2
		nb[mk(add_months(nowdate(), k))] = {"k": k, "v": flt(sc.new_business_sqft_per_month) * flt(sc.new_business_rate) * k * 0.2}
	cum = 0
	for k in sorted(buckets)[:9]:
		b = buckets[k]; net = b["inv"] + b["ms"] + b["new"] - flt(sc.monthly_overheads); cum += net
		rows.append({"month": k, "inv": b["inv"], "ms": b["ms"], "new": b["new"], "oh": flt(sc.monthly_overheads), "net": net, "cum": cum, "ren": ren.get(k, 0), "nb": (nb.get(k) or {}).get("v", 0), "nb_k": (nb.get(k) or {}).get("k", 0), "n_inv": cnt.get(k, [0, 0, 0])[0], "n_ms": cnt.get(k, [0, 0, 0])[1], "n_ren": cnt.get(k, [0, 0, 0])[2], "delay": delay, "renew_pct": flt(sc.renewal_rate_pct), "nb_sqft": flt(sc.new_business_sqft_per_month), "nb_rate": flt(sc.new_business_rate)})
	chart = {"data": {"labels": [r["month"] for r in rows], "datasets": [{"name": "Net cash", "values": [r["net"] for r in rows]}]}, "type": "line"}
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
