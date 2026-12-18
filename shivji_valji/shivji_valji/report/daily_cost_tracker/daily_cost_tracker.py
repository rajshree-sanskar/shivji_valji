import frappe
from frappe.utils import add_days, add_months, cint, date_diff, flt, get_first_day, get_last_day, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Date", "date", "Date"], ["Shed", "shed", "Link", "Shed", 110], ["Site / Plant", "plant", "Data", "", 160], ["Labour", "labour", "Currency"], ["Material", "material", "Currency"], ["Transport", "transport", "Currency"], ["Equipment Hire", "equipment", "Currency"], ["Expenses", "expense", "Currency"], ["Total", "total", "Currency"]]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows, chart, summary = [], None, None
	args = []
	cond = ""
	if filters.shed: cond += " and s.name=%s"; args.append(filters.shed)
	if filters.plant: cond += " and s.plant=%s"; args.append(filters.plant)
	if filters.from_date: cond += " and g.posting_date>=%s"; args.append(filters.from_date)
	data = frappe.db.sql(f"""select g.posting_date date, s.name shed, s.plant, coalesce(a.custom_cost_category,'Other') cat, sum(g.debit-g.credit) amt
		from `tabGL Entry` g join tabAccount a on a.name=g.account join tabShed s on s.cost_center=g.cost_center where g.is_cancelled=0 and a.root_type='Expense' {cond} group by 1,2,4 order by 1 desc""", args, as_dict=1)
	agg = {}
	mp = {"Labour": "labour", "Material": "material", "Transport": "transport", "Equipment Hire": "equipment", "Expense": "expense", "Other": "expense"}
	for d in data:
		r = agg.setdefault((d.date, d.shed), {"date": d.date, "shed": d.shed, "plant": d.plant, "labour": 0, "material": 0, "transport": 0, "equipment": 0, "expense": 0, "total": 0})
		r[mp.get(d.cat or "Other", "expense")] += flt(d.amt); r["total"] += flt(d.amt)
	rows = list(agg.values())
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
