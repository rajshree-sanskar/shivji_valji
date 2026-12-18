import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Group", "grp", "Data", "", 220], ["Spend", "amt", "Currency"], ["Bills", "n", "Int"], ["% of Total", "pct", "Percent"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	by = filters.by or "Category"
	q = {"Category": "coalesce(i.item_group,'-')", "Site / Shed": "coalesce(p.custom_shed,'Head office')", "Vendor": "p.supplier"}[by]
	data = frappe.db.sql(f"select {q} grp, sum(pi.base_net_amount) amt, count(distinct p.name) n from `tabPurchase Invoice Item` pi join `tabPurchase Invoice` p on p.name=pi.parent left join tabItem i on i.name=pi.item_code where p.docstatus=1 group by 1 order by amt desc", as_dict=1)
	tot = sum(d.amt for d in data) or 1
	rows = [{**d, "pct": d.amt / tot * 100, "tot": tot} for d in data]
	chart = {"data": {"labels": [r["grp"] for r in rows[:10]], "datasets": [{"name": "Spend", "values": [r["amt"] for r in rows[:10]]}]}, "type": "pie"}
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
