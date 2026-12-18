"""Fleet Utilisation: how much of the reusable fleet is out on rent, today and time-weighted over a period.

Location of every unit comes from the stock ledger:
  Site ...            -> on rent at a client site
  Yard / Stores       -> idle, available to rent
  Job Work ...        -> with a job worker (repair, fabrication)
  Goods In Transit    -> moving between yard and site
  Scrap and Loss      -> written off (excluded from the owned fleet)
"""
import frappe
from frappe.utils import add_days, date_diff, flt, getdate, nowdate

from shivji_valji.report_utils import cols

SPEC = [["Item", "item", "Link", "Item", 130], ["Name", "name", "Data", "", 170], ["Class", "cls", "Data", "", 130],
	["Owned Qty", "total", "Float"], ["On Rent Today", "deployed", "Float"], ["Idle in Yard", "idle", "Float"], ["With Job Workers", "jw", "Float"],
	["Utilisation Today %", "util", "Percent"], ["Avg Utilisation (period) %", "avg_util", "Percent"],
	["Qty-days on Rent", "qd_rent", "Float"], ["Qty-days Owned", "qd_owned", "Float"],
	["Loss %", "lossp", "Percent"], ["Repairs Logged", "repairs", "Int"], ["Stock Value", "value", "Currency"]]


def bucket(wh):
	if wh.startswith("Site "):
		return "site"
	if wh.startswith(("Yard", "Stores")):
		return "idle"
	if "Job Work" in wh:
		return "jw"
	if wh.startswith("Scrap"):
		return "loss"
	return "transit"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	to_date = getdate(filters.to_date or nowdate())
	from_date = getdate(filters.from_date or add_days(to_date, -89))
	days = date_diff(to_date, from_date) + 1
	rows = []
	for i in frappe.get_all("Item", filters={"custom_tracking": ["in", ["Serialised Reusable", "Bulk Reusable"]]}, fields=["name", "item_name", "custom_tracking"]):
		sle = frappe.db.sql("""select posting_date, warehouse, actual_qty from `tabStock Ledger Entry`
			where item_code=%s and is_cancelled=0 and posting_date<=%s order by posting_date, posting_time, creation""", (i.name, to_date), as_dict=1)
		bal = {"site": 0, "idle": 0, "jw": 0, "loss": 0, "transit": 0}
		k = 0
		# opening position on from_date
		while k < len(sle) and sle[k].posting_date < from_date:
			bal[bucket(sle[k].warehouse)] += flt(sle[k].actual_qty); k += 1
		qd_rent = qd_owned = 0.0
		for n in range(days):
			d = add_days(from_date, n)
			while k < len(sle) and sle[k].posting_date <= d:
				bal[bucket(sle[k].warehouse)] += flt(sle[k].actual_qty); k += 1
			owned = bal["site"] + bal["idle"] + bal["jw"] + bal["transit"]
			qd_rent += max(bal["site"], 0); qd_owned += max(owned, 0)
		owned = bal["site"] + bal["idle"] + bal["jw"] + bal["transit"]
		value = flt(frappe.db.sql("select sum(stock_value) from tabBin where item_code=%s", i.name)[0][0])
		rep_n = frappe.db.sql("select count(*) from `tabMaterial Upkeep Entry` where item=%s and upkeep_type in ('Repair','Refurbishment')", i.name)[0][0]
		rows.append({"item": i.name, "name": i.item_name, "cls": i.custom_tracking, "total": owned, "deployed": bal["site"], "idle": bal["idle"], "jw": bal["jw"],
			"util": bal["site"] / owned * 100 if owned else 0, "avg_util": qd_rent / qd_owned * 100 if qd_owned else 0,
			"qd_rent": round(qd_rent), "qd_owned": round(qd_owned),
			"lossp": bal["loss"] / (owned + bal["loss"]) * 100 if (owned + bal["loss"]) else 0, "repairs": rep_n, "value": value, "loss": bal["loss"], "period_days": days})
	chart = {"data": {"labels": [r["name"][:22] for r in rows], "datasets": [{"name": "Utilisation today %", "values": [round(r["util"], 1) for r in rows]},
		{"name": "Avg utilisation (period) %", "values": [round(r["avg_util"], 1) for r in rows]}]}, "type": "bar", "colors": ["#f7931e", "#8a8f98"], "height": 280}
	tot_r = sum(r["qd_rent"] for r in rows); tot_o = sum(r["qd_owned"] for r in rows)
	summary = [{"label": "Fleet utilisation (period, time-weighted)", "value": round(tot_r / tot_o * 100, 1) if tot_o else 0, "datatype": "Percent", "indicator": "gray"},
		{"label": "Industry target band", "value": "65% - 75%", "datatype": "Data", "indicator": "gray"}]
	return cols(SPEC), rows, None, chart, summary


from shivji_valji.report_utils import beautify  # noqa: E402

execute = beautify(execute)
